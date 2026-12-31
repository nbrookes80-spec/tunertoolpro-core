"""Turn an adapter's reply text (headers and spaces off) into whole messages.

A short answer is one line per module. A long CAN answer is spread over several lines: a length line such as
"014", then "0:...", "1:..." and so on. Those are joined back into one message and cut to the stated length.
"""

import re

_LENGTH = re.compile(r'[0-9A-F]{3}')
_FRAME = re.compile(r'([0-9A-F]):([0-9A-F]+)')


def messages(text):
    """The reply as a list of hex strings, one per message. Lines that are not hex are dropped."""
    found, parts, length = [], [], 0

    def finish():
        if parts:
            joined = ''.join(parts)
            found.append(joined[:length * 2] if length else joined)
            parts.clear()

    for line in text.upper().replace('SEARCHING...', '\n').splitlines():
        line = line.replace(' ', '').strip()
        frame = _FRAME.fullmatch(line)
        if frame:
            if frame.group(1) == '0':
                finish()
            parts.append(frame.group(2))
        elif _LENGTH.fullmatch(line):
            finish()
            length = int(line, 16)
        elif re.fullmatch(r'[0-9A-F]+', line):
            finish()
            length = 0
            found.append(line)
    finish()
    return found
