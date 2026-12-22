# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

### Changes

- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.5.0
- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.4.0
- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.3.1
- update mex-model to 5.3

### Deprecated

### Removed

### Fixed

### Security

## [4.0.0] - 2026-12-14

### Added

- `mapping` entrypoint to generate an artificial mapping YAML for a given stem type
- `anonymize` entrypoint to anonymize mapping and filter YAML files or folders:
  comments are dropped, `setValues` are replaced with dummy values of the same type
  and shape, and references in `forValues` and `transformValues` are replaced with
  similarly formatted synonyms of dummy persons, units and organizations
- filters get their `forValues` anonymized based on the extracted
  field named in `fieldInPrimarySource`
- anonymized YAML quotes strings that YAML 1.1 parsers read as booleans, numbers
  or nulls (e.g. `No`) and has no trailing whitespace
- docker image ships the `mapping` and `anonymize` entrypoints, too
  (e.g. `docker run --entrypoint anonymize ...`)

### Changes

- prepare for mex-model 5.3 support
- derive default models from mex-common, adding `Consent`, `Location`,
  `PrimarySource` and `ResourceSeries` to the generated items
- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.2.0

### Removed

- BREAKING: removed `mex.artificial.main.main` and renamed
  `mex.artificial.main.artificial` to `merged_command`, the `artificial` script now
  points to `mex.artificial.main:merged`

### Fixed

- stop generating invalid values for fields with a pattern but without examples

## [3.2.1] - 2026-11-30

### Changes

- update mex-common version dependency and tests
- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.1.0

### Fixed

- fix linting errors and update according to to mex-common updates

## [3.2.0] - 2026-10-21

### Added

- python 3.15 support

## [3.1.0] - 2026-10-16

### Changes

- update dependency to mex-common with model 5.2

### Fixed

- Lock file maintenance with fixed linting error

## [3.0.4] - 2026-09-28

### Changes

- Update tooling and lock file

## [3.0.3] - 2026-09-14

### Fixed

- use correct user in dockerfile for out folder

## [3.0.2] - 2026-09-14

### Changes

- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.0.1
- new template https://github.com/robert-koch-institut/mex-template/releases/tag/2.0.0
- update mex-common to 3.4.1 and mex-model to 5.1.4

## [3.0.1] - 2026-08-25

### Changes

- new template https://github.com/robert-koch-institut/mex-template/releases/tag/1.5.0
- updated template to https://github.com/robert-koch-institut/mex-template/commit/192830

### Fixed

- update test data to new model version
- added noqa to artificial function to fix linting error

## [3.0.0] - 2026-06-24

### Changes

- update mex-common dependency
- updated template to https://github.com/robert-koch-institut/mex-template/commit/11612b

## [2.0.1] - 2026-06-19

### Changes

- update mex-common dependency
- updated template to https://github.com/robert-koch-institut/mex-template/commit/52887e

## [2.0.0] - 2026-05-26

### Added

- BREAKING: creation of artificial data for workflow rule
  - this rule defines forbidden targets for publishing of merged items
  - If your repo depends on mex-artificial and mex-common and mex-backend, make
    sure to update all to versions that include the workflow rule

### Changes

- updated template to https://github.com/robert-koch-institut/mex-template/commit/dd987e

## [1.4.1] - 2026-04-01

### Changes

- updated template to https://github.com/robert-koch-institut/mex-template/commit/43f715
- updated template to https://github.com/robert-koch-institut/mex-template/commit/172aac
- updated template to https://github.com/robert-koch-institut/mex-template/commit/491e2d
- updated template to https://github.com/robert-koch-institut/mex-template/commit/0c16a6

## [1.4.0] - 2026-02-16

### Added

- python 3.14 support

### Changes

- upgrade mex-model to 4.10 and mex-common to 1.14
- updated template to https://github.com/robert-koch-institut/mex-template/commit/81bc5b
- change the docker build to multi-stage build

## [1.3.3] - 2026-01-23

### Changes

- updated template to https://github.com/robert-koch-institut/mex-template/commit/33ca3a
- updated mex-common to 1.13.1 and mex-model to 4.9.1

## [1.3.2] - 2026-01-22

### Fixed

- fixed argument syntax of uv export

## [1.3.1] - 2026-01-22

### Fixed

- remove locked-requirements file creation from makefile

## [1.3.0] - 2026-01-22

### Added

- added support for python 3.11 - 3.13

### Changes

- updated template to https://github.com/robert-koch-institut/mex-template/commit/ad26e4
- updated template to https://github.com/robert-koch-institut/mex-template/commit/203934
- updated template to https://github.com/robert-koch-institut/mex-template/commit/7c3e75
- clarify docker run example in README
- lock file maintenance 2026-01-19: update test data
- updated template to https://github.com/robert-koch-institut/mex-template/commit/b87502
- switch package manager from pdm to uv

### Fixed

- remove unrecognized french language in test text type and replace with 'null'

## [1.2.1] - 2025-11-25

### Changes

- loosen rich and typer version constraints

## [1.2.0] - 2025-11-25

### Added

- add helper to generate extracted items along with an associated rule-set
- add helper to generate standalone rule-sets
- add helpers to artificial items as infinite streams or fixed-length lists

### Changes

- updated template to https://github.com/robert-koch-institut/mex-template/commit/a67c71
- updated template to https://github.com/robert-koch-institut/mex-template/commit/ef0348
- updated template to https://github.com/robert-koch-institut/mex-template/commit/6009e2
- updated template to https://github.com/robert-koch-institut/mex-template/commit/3c389d
- BREAKING: change `generate_*` helper functions to infinite generators
- BREAKING: change merged item generation to use extracted and rule items
- change reference generation so that items can be ingested in generated order
- improve CLI with progress bar and progressive generation/file-writing
- update mex-common to 1.10

## [1.1.0] - 2025-10-22

### Changes

- update mex-common to 1.7
- change email generation to derive generation from mex-model examples

## [1.0.0] - 2025-08-21

### Changes

- update mex-common to 1.0
- bump cookiecutter template to b18156

## [0.5.4] - 2025-07-28

### Changes

- update mex-common to 0.65

## [0.5.3] - 2025-07-24

### Changes

- update mex-common to 0.64
- bump cookiecutter template to e886ec

## [0.5.2] - 2025-07-17

### Changes

- update mex-common to 0.63

## [0.5.1] - 2025-07-07

### Changes

- update mex-common to 0.62.1

## [0.5.0] - 2025-06-17

### Changes

- use mex-common from pypi

## [0.4.5] - 2025-06-17

### Fixed

- resolve pypi issues

## [0.4.4] - 2025-06-17

### Fixed

- fix pypi url

## [0.4.3] - 2025-06-17

### Added

- running github release action publishes to pypi

## [0.4.2] - 2025-05-19

### Changes

- bump cookiecutter template to ed5deb

## [0.4.1] - 2025-05-12

### Changes

- update cookiecutter template to 08b84c

## [0.4.0] - 2025-04-14

### Added

- added `--seed`, `--locale` and `--models` command line arguments

### Changes

- use merging logic from mex-common, instead of mex-backend
- implement artificial data generation without mex-extractors dependency

### Removed

- meshIds are not derived from asciimesh file anymore

## [0.3.0] - 2024-12-18

### Changes

- updated to the latest mex library versions

## [0.2.0] - 2024-11-22

### Added

- setup artificial data generation

## [0.1.0] - 2024-11-21

### Added

- initial project setup
