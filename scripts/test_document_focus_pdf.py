import hashlib
import json
import unittest


def exercise():
    if __package__:
        from .document_focus_pdf import compile_page, pdf
    else:
        from document_focus_pdf import compile_page, pdf

    with pdf.open() as doc:
        page = doc.new_page(width=400, height=300)
        page.insert_text((40, 55), "Entry one total due\nnext month only\nEntry two")
        data = doc.tobytes()
    spec = dict(sha256=hashlib.sha256(data).hexdigest(), page=1, source="Synthetic",
                duration=60, phrases=[dict(text="total due next month", start=3, end=50)])
    result = compile_page(data, spec)
    assert result["lines"] == ["total due", "next month"]
    assert result["release"] is False
    assert [(c["start"], c["end"]) for c in result["props"]["cues"]] == [(3,26),(26,50)]
    with pdf.open(stream=data, filetype="pdf") as doc:
        page = doc[0]
        for line, cue in zip(result["lines"], result["props"]["cues"]):
            rect, = page.search_for(line)
            a = cue["anchor"]
            assert max(abs(x-y) for x,y in zip(rect*pdf.Matrix(2,2),
                (a["x"],a["y"],a["x"]+a["w"],a["y"]+a["h"]))) < .01
    for change in [dict(sha256="wrong"),dict(page=0),dict(page=2),dict(source=" "),dict(duration=0),dict(phrases=[])] + [
            dict(phrases=[dict(spec["phrases"][0], **kw)]) for kw in
            [dict(text="Entry"),dict(text="tot"),dict(text="missing"),dict(end=6)]]:
        try:
            compile_page(data, dict(spec, **change))
        except ValueError:
            continue
        raise AssertionError(change)
    return result


class PdfTest(unittest.TestCase):
    def test_phrase(self):
        exercise()


if __name__ == "__main__":
    print(json.dumps(exercise()))
