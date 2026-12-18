# The file

One JSON object: `{"version": 1, "items": [...]}`, or version 2 once an item has tags: every item then also holds `"tags": ["home"]`. A file is written as version 2 only when some item has a tag. An item is `{"id": 3, "title": "Buy milk", "done": false}`.

A file that does not exist is an empty list. A file with another version than the ones this release knows (today 1 and 2) is refused with the message `unsupported version N`. A save writes the whole file with an indent of 2 and a final newline.
