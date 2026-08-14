# Article Versioning Protocol

Package versions use SemVer; article content uses `major.minor.patch`.
- major: central thesis or architecture changes fundamentally
- minor: new section, evidence set, or substantive angle
- patch: typo/format/non-semantic repair

Every deliverable writes `article_version_log` with parent_version, change_type, changed_sections, reason, content_hash, and package_version. Migrations must never silently rewrite historical records.
