"""Reject unpinned/unsafe release profiles before packaging or creating output."""
import json
import unittest
from unittest.mock import Mock, patch

import prepare_vita3k_release as release


class Vita3KReleaseProfileTests(unittest.TestCase):
    def profile(self):
        return dict(version='0.9.3', source=str(release.ROOT/'work/vita/source-test'),
                    zip_name='test.zip', audit_sha256='a'*64, zip_bytes=10,
                    zip_sha256='b'*64, components=160)

    def invoke(self, profile):
        source = Mock()
        source.read_text.return_value = json.dumps(profile)
        release.build(release.ROOT/'work/vita/profile-unit-test-unused', source_profile=source)

    def test_incomplete_or_extra_fields_rejected(self):
        for action in ('missing','extra'):
            profile=self.profile()
            if action=='missing':del profile['audit_sha256']
            else:profile['unknown']=True
            with self.assertRaisesRegex(ValueError,'profile fields'):
                self.invoke(profile)

    def test_bad_pins_paths_versions_counts_rejected(self):
        for key,value in [('version','../0.9.3'),('source',str(release.ROOT)),
                          ('zip_name','../test.zip'),('audit_sha256','bad'),
                          ('zip_sha256','bad'),('zip_bytes',0),
                          ('components',0),('components',590),('components',True)]:
            profile=self.profile();profile[key]=value
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                self.invoke(profile)

    def test_actual_audit_must_match_pin(self):
        with patch.object(release,'describe',return_value=dict(bytes=10,sha256='c'*64)):
            with self.assertRaisesRegex(ValueError,'Target audit changed'):
                self.invoke(self.profile())


if __name__=='__main__':
    unittest.main()
