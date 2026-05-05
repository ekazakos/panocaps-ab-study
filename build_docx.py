#!/usr/bin/env python3
"""Generate study_design.docx with the plan + calibration examples."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = Path(__file__).resolve().parent / "study_design.docx"
IMG_DIR = Path("/scratch/project_465002896/PanoCaps/images/test_val")

# ---------- Calibration examples ----------
CALIBRATION = [
    {
        "title": "Example 1 — Completeness",
        "image_id": "COCONut__000000182155",
        "caption_a": (
            "a girl in a white shirt playing wii. a girl in a blue shirt playing wii."
        ),
        "caption_b": (
            "In a moment of competitive fun, two young women are standing in a living "
            "room, enthusiastically playing a motion-controlled video game. The woman "
            "on the left, wearing a light blue tank top, leans forward with a smile, "
            "holding a white controller. Her arm extends over her shoulder to guide "
            "the woman on the right, who is wearing a white top and jeans. The woman "
            "on the right holds a white Nintendo Wii controller in each hand, "
            "completely absorbed in the game. The players are standing in front of a "
            "dark brown leather couch, which has a yellow pillow on it. The room has "
            "light yellow walls, and a dark brown curtain is visible on the far right."
        ),
        "verdict": {
            "accuracy": "Tie — Caption A is too brief to make many testable claims, "
                         "while Caption B's specifics (clothing colors, controllers, "
                         "couch, yellow wall, dark curtain) all match the image, "
                         "except for the woman on the left guiding the other.",
            "completeness": "Caption B clearly wins. Caption A only states 'two girls "
                             "playing wii'; Caption B covers the room, posture, "
                             "expression, controllers, couch, pillow, walls, curtain.",
            "overall": "Caption B. The activity is correctly identified by both, but "
                        "Caption A omits almost everything else in the image.",
        },
        "teach": (
            "An accurate but extremely sparse caption is not 'complete'. Reward "
            "captions that go beyond the central activity to cover background, "
            "people's appearance, and salient room details — provided those details "
            "are correct."
        ),
    },
    {
        "title": "Example 2 — Accuracy / hallucinations",
        "image_id": "VIPSeg__1414__1XP47lR43s_00000513",
        "caption_a": (
            "In a well-lit bookstore, eight people are shopping for books. A man in a "
            "black vest holds a book in his hand as he talks to a woman in a black "
            "jacket. They stand in front of a shelf filled with books. On a light "
            "wood counter in the foreground, a large book with a black and white "
            "striped cover is propped up next to two white cylindrical speakers. The "
            "store has a patterned wall and a white ceiling. A woman in a dark "
            "jacket with a yellow bag is looking at the books on another shelf. A "
            "man in a black jacket stands near the counter, and a partially visible "
            "woman is looking at the books on the left."
        ),
        "caption_b": (
            "In a well-lit bookstore with a patterned wall and a white ceiling, "
            "five people browse the store. A wooden counter with a large bookstand "
            "and a book stand on it separates the two aisles. The aisle on the left "
            "features a tall shelf filled with books arranged in rows. The aisle on "
            "the right has a tall shelf with a sign that reads “Science & Nature”. "
            "A black lamp hanging from the ceiling is visible on the right."
        ),
        "verdict": {
            "accuracy": "Caption B wins. Both captions miscount people, but Caption A "
                         "introduces more details that aren't actually visible — the "
                         "older man is reading alone, not 'talking to a woman', and "
                         "only one cylindrical speaker-like device sits on the "
                         "counter, not two.",
            "completeness": "Caption A covers more individuals and the foreground "
                             "objects in more detail; Caption B mentions the "
                             "'Science & Nature' sign and the layout that A misses. "
                             "Roughly comparable — slight edge to A on people, "
                             "slight edge to B on the shelves.",
            "overall": "Caption B. Even though Caption A is more detailed, more "
                        "fabricated interactions and objects matter more than the "
                        "extra coverage.",
        },
        "teach": (
            "Length and detail are good — but only when they are correct. A long "
            "caption that confidently asserts an action that isn't happening, or a "
            "garment that isn't there, should lose on accuracy and usually on "
            "overall preference. Spend a moment scanning the image specifically for "
            "the concrete claims each caption makes."
        ),
    },
    {
        "title": "Example 3 — When both captions are good (tie / overall preference)",
        "image_id": "COCONut__000000350405",
        "caption_a": (
            "A snowboarder wearing a beige jacket, black pants, and a helmet with "
            "goggles is captured in a low, aerodynamic tuck on a black snowboard, "
            "carving down a snowy slope on a snow-covered mountain. In the "
            "background, another person is seen on the slope under a clear blue sky."
        ),
        "caption_b": (
            "A snowboarder wearing a beige jacket, dark pants, and red goggles "
            "leans forward on a black snowboard as they carve down a snowy slope, "
            "kicking up a spray of powder. In the background, another person is "
            "visible on the left, while a snow-covered mountain rises against a "
            "bright blue sky with a few wispy clouds."
        ),
        "verdict": {
            "accuracy": "Slight edge to Caption B. The sky has a few wispy clouds, "
                         "which Caption B mentions and Caption A wrongly calls "
                         "'clear'. Otherwise both captions match the image.",
            "completeness": "Caption B mentions the spray of powder being kicked up "
                             "and the clouds; Caption A mentions the helmet and the "
                             "tuck posture. Roughly equal.",
            "overall": "Tie or a small edge to Caption B. Both convey the scene "
                        "well; this is exactly the situation 'Tie' is for if you "
                        "find yourself splitting hairs.",
        },
        "teach": (
            "Sometimes both captions are good and the only differences are minor. "
            "Small inaccuracies (e.g. 'clear sky' when there are wispy clouds) are "
            "worth noting, but if you are genuinely torn, choose 'Tie' rather than "
            "guessing. Ties are a real signal — they tell us when the models are "
            "indistinguishable on a given image."
        ),
    },
]


# ---------- Build doc ----------
def add_h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    return p


def add_p(doc, text, bold=False, italic=False, size=11):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    return p


def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


def add_caption_box(doc, label, text):
    p = doc.add_paragraph()
    r = p.add_run(label)
    r.bold = True
    r.font.size = Pt(11)
    p2 = doc.add_paragraph()
    r2 = p2.add_run(text)
    r2.font.size = Pt(11)
    p2.paragraph_format.left_indent = Inches(0.25)


def main():
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # Title
    title = doc.add_heading("PanoCaps Human A/B Study — Design", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    r = p.add_run("Pairwise human evaluation of PANORAMA captions vs Sa2VA baselines.")
    r.italic = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------ Plan ------
    add_h(doc, "Plan", level=1)

    add_h(doc, "Criteria — one study, three forced-choice questions per trial", level=2)
    add_bullet(doc, "Accuracy (no hallucinations)", bold_prefix=None)
    add_bullet(doc, "Completeness (covers what's in the image)")
    add_bullet(doc, "Overall preference")
    add_p(doc,
          "Drop length, fluency, details, and the separate attributes/relationships "
          "study. The 'overall preference' question resolves any precision/recall "
          "conflict between accuracy and completeness. This triad mirrors CapArena "
          "(ACL Findings 2025) and CAPability (2025), and the precision/recall "
          "framing is the THumB protocol (NAACL 2022).")

    add_h(doc, "Sampling — everyone sees the same 100", level=2)
    add_p(doc,
          "Full overlap is standard for lab pools (matches THumB and ShareGPT4V); "
          "per-rater unique sets only pay off at crowd scale (Chatbot-Arena style).")

    add_h(doc, "Aggregation", level=2)
    add_bullet(doc, "Win rate per criterion: ",
               bold_prefix=None)
    p = doc.paragraphs[-1]
    p.runs[0].text = ""
    r = p.add_run("Win rate per criterion. ")
    r.bold = True
    p.add_run(
        "Fraction of trials where PANORAMA was picked, with ties counting as 0.5 "
        "each. Computed separately for PANORAMA vs Sa2VA-orig and PANORAMA vs "
        "Sa2VA-ft. This is the Chatbot Arena / AlpacaEval convention.")

    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run("95% CI via cluster bootstrap over participants. ")
    r.bold = True
    p.add_run(
        "Resample whole participants (with replacement) 10,000 times, recompute the "
        "win rate each time, take the 2.5th–97.5th percentiles. Resampling "
        "participants — not individual trials — gives an honest CI, since "
        "judgments from the same person are correlated.")

    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run("Inter-rater agreement: Fleiss' κ per criterion. ")
    r.bold = True
    p.add_run(
        "0–1 scale, ≥0.4 moderate, typical for caption studies. Report raw "
        "agreement % alongside.")

    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run("Skip Sa2VA-orig vs Sa2VA-ft head-to-head. ")
    r.bold = True
    p.add_run(
        "Not needed for the paper claim; cover that ablation with automated metrics. "
        "Frame the claim explicitly as 'PANORAMA preferred over each baseline' — "
        "the star design (PANORAMA on every trial) cannot support a global "
        "Bradley-Terry / Elo ranking.")

    add_h(doc, "Must-haves", level=2)
    add_bullet(doc,
               "Three calibration examples at the start of the study (see below), "
               "shown with the image, both captions, the answer per criterion, and "
               "a one-paragraph rationale. Used for instruction only — not for "
               "filtering raters.")
    add_bullet(doc,
               "No formal attention checks. Raters are lab students with no "
               "filtering downstream, so attention checks would add friction "
               "without enabling a corrective action. Rely on calibration + clear "
               "instructions instead.")
    add_bullet(doc,
               "Trial order randomised per session; A/B side randomised per trial; "
               "model identities hidden from the participant.")
    add_bullet(doc,
               "Pre-specify the analysis plan (this document, timestamped) before "
               "data collection.")

    # ------ Calibration examples ------
    add_h(doc, "Calibration examples", level=1)
    add_p(doc,
          "Each calibration example is shown to participants before the 100-trial "
          "study begins. Participants see the image and the two captions; the "
          "researcher walks through the verdict and rationale on each criterion. "
          "These three images are drawn from the test set but are NOT among the "
          "100 study images.")

    for ex in CALIBRATION:
        add_h(doc, ex["title"], level=2)

        img_path = IMG_DIR / f"{ex['image_id']}.jpg"
        # Pick a width that fits an A4 page with margins.
        doc.add_picture(str(img_path), width=Inches(5.0))
        # Center the picture
        last = doc.paragraphs[-1]
        last.alignment = WD_ALIGN_PARAGRAPH.CENTER

        cap = doc.add_paragraph()
        r = cap.add_run(f"Image ID: {ex['image_id']}")
        r.italic = True
        r.font.size = Pt(9)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER

        add_caption_box(doc, "Caption A", ex["caption_a"])
        add_caption_box(doc, "Caption B", ex["caption_b"])

        # Verdict table
        v = ex["verdict"]
        p = doc.add_paragraph()
        r = p.add_run("Verdict")
        r.bold = True
        for k, label in [("accuracy", "Accuracy"), ("completeness", "Completeness"), ("overall", "Overall preference")]:
            p = doc.add_paragraph(style="List Bullet")
            r = p.add_run(f"{label}: ")
            r.bold = True
            p.add_run(v[k])

        p = doc.add_paragraph()
        r = p.add_run("Take-away: ")
        r.bold = True
        p.add_run(ex["teach"])

    doc.save(str(OUT))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
