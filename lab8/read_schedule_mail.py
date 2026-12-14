"""Print the newest administrator schedule from a dedicated IMAPS inbox."""

import imaplib
import os
import ssl
import sys
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr


def read_schedule():
    host = os.environ["LAB8_IMAP_HOST"]
    user = os.environ["LAB8_IMAP_USER"]
    password = os.environ["LAB8_IMAP_PASSWORD"]
    sender = os.environ["LAB8_SCHEDULE_SENDER"].casefold()
    port = int(os.environ.get("LAB8_IMAP_PORT", "993"))
    with imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=5) as inbox:
        if inbox.login(user, password)[0] != "OK" or inbox.select("INBOX", readonly=True)[0] != "OK":
            raise RuntimeError("IMAP login or inbox selection failed")
        status, rows = inbox.uid("search", None, "FROM", '"' + sender.replace("\\", "\\\\").replace('"', '\\"') + '"',
                                 "SUBJECT", '"LAB8 SCHEDULE"')
        if status != "OK":
            raise RuntimeError("IMAP search failed")
        for uid in reversed(rows[0].split()[-20:]):
            status, records = inbox.uid("fetch", uid, "(BODY.PEEK[])")
            if status != "OK":
                raise RuntimeError("IMAP fetch failed")
            raw = next((record[1] for record in records if isinstance(record, tuple)), None)
            if raw is None:
                continue
            message = BytesParser(policy=policy.default).parsebytes(raw)
            if parseaddr(str(message["From"]))[1].casefold() != sender or message["Subject"] != "LAB8 SCHEDULE":
                continue
            body = message.get_body(preferencelist=("plain",))
            if body is None:
                raise ValueError("the schedule email has no text/plain body")
            result = body.get_content().strip()
            if not result or len(result) > 1024:
                raise ValueError("the schedule email is empty or too long")
            # Normalize typographic dashes before writing to the Windows pipe.
            return result.replace("–", "-").replace("—", "-")
    return None


if __name__ == "__main__":
    try:
        schedule = read_schedule()
        if schedule is not None:
            print(schedule)
    except Exception as error:
        print(f"Schedule mail: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
