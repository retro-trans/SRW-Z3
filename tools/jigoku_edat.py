"""Narrow v4/local-license EDAT writer preserving the original NPD identity.

Format references (independent Python implementation):
https://github.com/RPCS3/rpcs3/blob/master/rpcs3/Crypto/unedat.cpp
https://github.com/RPCS3/rpcs3/blob/master/rpcs3/Crypto/key_vault.h
https://github.com/ErikPshat/data_npmake/blob/master/Linux/make_npdata.c

Supports only this game's uncompressed 0x3c / 16KiB format. Content ID,
developer/title hashes, digest and license type are retained exactly. Uses
the supplied matching RAP; never converts to a free/debug license. Modified
data cannot retain Sony ECDSA authenticity: RPCS3/modified-console candidate
only, not stock firmware. No keys are logged or written by this module.
"""
import hashlib
import hmac
import struct
from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC

RAP_KEY = bytes.fromhex('869f7745c13fd890ccf29188e3cc3edf')
ORDER = bytes.fromhex('0c030604010b0f08020700050a0e0d09')
E1 = bytes.fromhex('a93e1fd67c55a329b75fdda62a95c7a5')
E2 = bytes.fromhex('67d45da3296d006a4e7c537bf5538c74')
EDAT_KEY = bytes.fromhex('4ca9c14b01c95309969bec68aa0bc081')
ZERO = bytes(16)
BLOCK = 0x4000


def rif_key(rap):
    if len(rap) != 16:
        raise ValueError('Expected a 16-byte RAP')
    key = bytearray(AES.new(RAP_KEY,AES.MODE_CBC,ZERO).decrypt(rap))
    for _ in range(5):
        for pos in ORDER:
            key[pos] ^= E1[pos]
        for i in range(15,0,-1):
            key[ORDER[i]] ^= key[ORDER[i-1]]
        borrow = 0
        for pos in ORDER:
            value = (key[pos]-borrow) & 255
            borrow = (borrow if borrow and value == 255 else int(value < E2[pos]))
            key[pos] = (value-E2[pos]) & 255
    return bytes(key)


def cmac(key, data):
    return CMAC.new(key,ciphermod=AES,msg=data).digest()


def unwrap_key(key):
    return AES.new(EDAT_KEY,AES.MODE_CBC,ZERO).decrypt(key)


def header(raw):
    if len(raw)<256 or raw[:4]!=b'NPD\0':
        raise ValueError('Not an NPD container')
    if struct.unpack_from('>3I',raw,4)!=(4,2,0):
        raise ValueError('Only v4 local-license common EDAT is supported')
    if struct.unpack_from('>II',raw,128)!=(0x3c,BLOCK):
        raise ValueError('Unsupported compression/flags/block size')
    return struct.unpack_from('>Q',raw,136)[0]


def block_keys(npd, rif, number):
    aes = AES.new(rif,AES.MODE_ECB)
    key = aes.encrypt(npd[96:108]+struct.pack('>I',number))
    return unwrap_key(key), unwrap_key(aes.encrypt(key))+bytes(4)


def decode(raw, rap):
    size=header(raw); rif=rif_key(rap); out=bytearray(); metadata=[]
    for i in range((size+BLOCK-1)//BLOCK):
        pos=256+i*(BLOCK+32); part=raw[pos:pos+32]
        length=min(BLOCK,size-i*BLOCK); padded=(length+15)&~15
        cipher=raw[pos+32:pos+32+padded]
        if len(part)!=32 or len(cipher)!=padded:
            raise ValueError('Truncated EDAT')
        key,hkey=block_keys(raw,rif,i)
        expected=bytes(a^b for a,b in zip(part[:16],part[16:]))+part[16:20]
        if not hmac.compare_digest(hmac.new(hkey,cipher,hashlib.sha1).digest(),expected):
            raise ValueError('EDAT block authentication failed')
        out.extend(AES.new(key,AES.MODE_CBC,raw[64:80]).decrypt(cipher)[:length])
        metadata.append(part)
    hkey=unwrap_key(rif)
    if not hmac.compare_digest(cmac(hkey,b''.join(metadata)),raw[144:160]):
        raise ValueError('EDAT metadata authentication failed')
    if not hmac.compare_digest(cmac(hkey,raw[:160]),raw[160:176]):
        raise ValueError('EDAT header authentication failed')
    return bytes(out)


def encode(original, plaintext, rap):
    header(original); rif=rif_key(rap)
    out=bytearray(original[:256]); struct.pack_into('>Q',out,136,len(plaintext))
    metadata=[]
    for i,offset in enumerate(range(0,len(plaintext),BLOCK)):
        plain=plaintext[offset:offset+BLOCK]; plain+=bytes((-len(plain))%16)
        key,hkey=block_keys(original,rif,i)
        cipher=AES.new(key,AES.MODE_CBC,original[64:80]).encrypt(plain)
        mac=hmac.new(hkey,cipher,hashlib.sha1).digest()
        second=mac[16:]+bytes(12)
        part=bytes(a^b for a,b in zip(mac[:16],second))+second
        metadata.append(part);out.extend(part);out.extend(cipher)
    hkey=unwrap_key(rif)
    out[144:160]=cmac(hkey,b''.join(metadata))
    out[160:176]=cmac(hkey,out[:160])
    # Explicit unsigned candidate, not stale claims of valid Sony signatures.
    out[176:256]=bytes(80)
    out.extend(b'EDATA 4.0.0.W\0\0\0')
    assert out[:128]==original[:128]
    result=bytes(out)
    if decode(result,rap)!=plaintext:
        raise ValueError('Internal EDAT roundtrip failed')
    return result
