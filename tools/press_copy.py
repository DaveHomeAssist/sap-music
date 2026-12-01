"""Shared press-copy helpers for build-press-sheet.py and apply-content.py.

The press sheet PDF lays text into fixed boxes. The measurements below are
the single source for those boxes, so the editor checks can reject copy that
would not fit before it is published.
"""

# (width, font size, leading, height available) for the wrapped PDF paragraphs.
BIO_BOX = (330, 10.5, 13.4, 568 - 448)
BOOKING_BOX = (532, 12, 17, 223 - 150)
# Single-line fields: (font, size, width available).
TAGLINE_LINE = ('Helvetica', 15, 532)
ROLE_LINE = ('Helvetica-Bold', 10, 532)


def role_line(data):
    """The red caption under the tagline, e.g. PRODUCER + DJ  /  MIAMI, FL."""
    role = data['role'].upper().replace(' AND ', ' + ')
    return f"{role}  /  {data['location'].upper()}"


def press_bio(data):
    """The Markdown text bio published beside the PDF."""
    release = data['release']
    return (
        f"# {data['artist']}\n\n{data['tagline']}\n\n"
        f"## Biography\n\n{data['bio']}\n\n"
        f"## Booking and press\n\n{data['booking']}\n\n"
        f"Email: [{data['email']}](mailto:{data['email']})\n\n"
        f"Website: [erosynmusic.com]({data['website']})\n\n"
        f"## Scorcher\n\nReleased November 5, 2026. Dubstep. 3:30.\n\n"
        f"- [Spotify]({release['spotify']})\n"
        f"- [Apple Music]({release['appleMusic']})\n"
        f"- [SoundCloud]({release['soundcloud']})\n"
    )


def pdf_fit_problems(data):
    """Return the press-sheet fields that would overflow their PDF boxes.

    Needs ReportLab. Returns None when ReportLab is not installed, so callers
    can tell "fits" apart from "not measured".
    """
    try:
        from xml.sax.saxutils import escape
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfbase.pdfmetrics import stringWidth
        from reportlab.platypus import Paragraph
    except ImportError:
        return None

    problems = []
    for field, label, (width, size, leading, room) in (
        ('bio', 'Bio', BIO_BOX),
        ('booking', 'Booking text', BOOKING_BOX),
    ):
        style = ParagraphStyle('copy', fontName='Helvetica', fontSize=size, leading=leading)
        _, height = Paragraph(escape(data[field]), style).wrap(width, 500)
        if height >= room:
            lines = round(room // leading)
            problems.append(f'{label} is too long for the press sheet (it fits about {lines} lines there). Shorten it a little.')
    for label, text, (font, size, room) in (
        ('Tagline', data['tagline'], TAGLINE_LINE),
        ('Role and location', role_line(data), ROLE_LINE),
    ):
        if stringWidth(text, font, size) > room:
            problems.append(f'{label} is too long for one line on the press sheet. Shorten it.')
    return problems
