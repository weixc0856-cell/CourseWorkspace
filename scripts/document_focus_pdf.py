"""Compile literal PDF phrases into DocumentFocus props. No writes or OCR."""
import base64
import hashlib
import json
import sys
from itertools import groupby
from pathlib import Path

import pymupdf as pdf


def compile_page(data, spec):
    if type(spec['duration']) is not int or spec['duration'] < 2:
        raise ValueError('Invalid duration')
    if not isinstance(spec['source'], str) or not 1 <= len(spec['source'].strip()) <= 48 or len(spec['source']) > 48:
        raise ValueError('Invalid credit')
    digest = hashlib.sha256(data).hexdigest()
    if digest != spec["sha256"]:
        raise ValueError("Document changed")
    page_no = spec["page"]
    if type(page_no) is not int or page_no < 1:
        raise ValueError("Invalid page")
    with pdf.open(stream=data, filetype="pdf") as doc:
        if page_no > len(doc):
            raise ValueError('Missing page')
        page = doc[page_no - 1]
        if page.rotation:
            raise ValueError("Rotated pages require manual review")
        words = page.get_text("words")
        tokens = [w[4] for w in words]
        cues, trace = [], []
        last = 0
        for request in spec["phrases"]:
            phrase = request["text"].split()
            matches = [i for i in range(len(words))
                       if tokens[i:i+len(phrase)] == phrase]
            if not phrase or len(matches) != 1:
                raise ValueError("Missing or ambiguous phrase")
            i = matches[0]
            hit = words[i:i+len(phrase)]
            if len({w[5] for w in hit}) != 1:
                raise ValueError("Phrase crosses text blocks")
            rows = [list(row) for _, row in groupby(hit, lambda w: w[6])]
            a, b = request["start"], request["end"]
            n = len(rows)
            if (type(a) is not int or type(b) is not int or a < last
                    or b > spec["duration"] or b-a < 2*n):
                raise ValueError("Invalid phrase timing")
            last = b
            for j, row in enumerate(rows):
                rect = pdf.Rect(row[0][:4])
                for word in row[1:]:
                    rect |= pdf.Rect(word[:4])
                if rect.is_empty or not page.rect.contains(rect):
                    raise ValueError("Invalid word bounds")
                x, y, r, bottom = rect * pdf.Matrix(2, 2)
                cues.append(dict(start=a+(b-a)*j//n, end=a+(b-a)*(j+1)//n,
                                 anchor=dict(x=x,y=y,w=r-x,h=bottom-y)))
                trace.append(" ".join(w[4] for w in row))
        if not cues:
            raise ValueError("No phrases")
        pix = page.get_pixmap(matrix=pdf.Matrix(2, 2))
        image = "data:image/png;base64," + base64.b64encode(pix.tobytes()).decode()
        return dict(sha256=digest, page=page_no, lines=trace, release=False,
                    duration=spec["duration"], props=dict(image=image, imageWidth=pix.width,
                    imageHeight=pix.height, source=spec["source"], cues=cues))


if __name__ == "__main__":
    print(json.dumps(compile_page(Path(sys.argv[1]).read_bytes(), json.load(sys.stdin))))
