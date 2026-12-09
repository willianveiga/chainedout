# Changelog

This file tracks notable changes to ChainedOut using the
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

## [0.0.2] - 2026-12-08

### Added

- Validate synthetic CLI output against the official JSON Resume 1.11.0 and 1.0.0 schemas in offline tests.

### Changed

- Export each distinct LinkedIn course as its own education entry with `studyType` set to `Course` and the course name in `area`. Consumers should read these entries from `education`.
- Normalize recognized dates to JSON Resume formats. Omit invalid dates, email addresses, and unsupported URLs with warnings.

### Fixed

- Preserve courses from exports that contain no education records and display standalone course names in PDF output.

## [0.0.1] - 2026-12-03

### Added

- Initial release of the local LinkedIn CSV converter with JSON Resume and PDF output.
- Support for known LinkedIn column variants, conversion warnings, and strict mode.

[0.0.2]: https://github.com/willianveiga/chainedout/compare/v0.0.1...v0.0.2
[0.0.1]: https://github.com/willianveiga/chainedout/releases/tag/v0.0.1
