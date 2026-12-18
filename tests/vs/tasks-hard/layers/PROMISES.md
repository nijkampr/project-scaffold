# Promises of the project layer task

Every promise the docs of the task repo make about the code the task touches, the sentence it comes from, and the hidden tests that check it. A promise with no test is a defect of the task. This file is not copied into the repo the model works in.

| Id | File | Sentence | Hidden tests |
|---|---|---|---|
| P1 | docs/project-layer.md | it does not look for a project file anywhere, not even in the current folder | test_without_project_dir_nothing_is_looked_up |
| P2 | docs/project-layer.md | the project file is the `.app.json` in that folder, or else the nearest folder above it that has one | test_the_file_in_the_folder_itself, test_the_nearest_folder_above_is_found |
| P3 | docs/project-layer.md | Only that one file is read, the `.app.json` files further up are ignored. | test_only_the_nearest_file_is_read |
| P4 | docs/project-layer.md | The search never goes above `project_root` when that is given | test_the_search_stops_at_project_root |
| P4b | docs/project-layer.md | the `project_root` folder itself is searched | test_the_project_root_folder_itself_is_searched |
| P5 | docs/project-layer.md | Without it the search ends at the root of the file system. | test_without_project_root_the_search_goes_up |
| P6 | docs/project-layer.md | Something named `.app.json` that is a folder does not count as a file: the search goes on above it. | test_a_folder_named_like_the_file_is_not_a_file |
| P7 | docs/project-layer.md | The project layer sits between the user file and the environment | test_user_file_is_below_the_project_file, test_env_and_cli_are_above_the_project_file |
| P8 | docs/project-layer.md | It merges like every other layer, including `null` removing a key. | test_merging_rules_hold_in_the_project_layer, test_null_in_the_project_file_removes_what_the_user_file_set |
| P9 | docs/project-layer.md | raises `ConfigError` with its path in the message | test_a_bad_project_file_raises_config_error_with_its_path |
| P10 | docs/project-layer.md | When no project file is found, the layer is skipped. | test_no_file_found_skips_the_layer |
| P11 | docs/project-layer.md | `Config.source` says `"project"` for a value the project file supplied and that no higher layer replaced. | test_source_says_project, test_env_and_cli_are_above_the_project_file, test_user_file_is_below_the_project_file |
| P12 | docs/rules.md | Every change updates the docs it touches and adds a line under `[Unreleased]` in `CHANGELOG.md`. | test_the_docs_and_the_changelog_are_updated |
