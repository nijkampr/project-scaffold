# The file

One JSON object: `{"version": 1, "items": [...]}`. An item is `{"id": 3, "title": "Buy milk", "done": false}`.

A file that does not exist is an empty list. A file with another version than the ones this release knows (today only 1) is refused with the message `unsupported version N`. A save writes the whole file with an indent of 2 and a final newline.
