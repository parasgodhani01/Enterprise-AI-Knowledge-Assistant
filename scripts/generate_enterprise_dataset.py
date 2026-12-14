from pathlib import Path
import csv, json, re, argparse, hashlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from xml.sax.saxutils import escape

COMPANY = "Nexora Technologies (fictional)"
DEPARTMENTS = {
    "hr": "Human Resources",
    "it": "Information Technology",
    "operations": "Operations",
    "support": "Customer Support",
    "engineering": "Engineering",
}
PREFIX = {
    "hr": "HR",
    "it": "IT",
    "operations": "OPS",
    "support": "SUP",
    "engineering": "ENG",
}
BLUE = colors.HexColor("#16324F")
TEAL = colors.HexColor("#087E83")
GRAY = colors.HexColor("#53677B")
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="PolicyTitle",
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=29,
        textColor=BLUE,
        spaceAfter=14,
    )
)
styles.add(
    ParagraphStyle(
        name="PolicySection",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=BLUE,
        spaceBefore=12,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="PolicyBody",
        fontName="Helvetica",
        fontSize=11,
        leading=16,
        textColor=colors.HexColor("#24384A"),
        spaceAfter=9,
    )
)
styles.add(
    ParagraphStyle(
        name="PolicySmall",
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=GRAY,
        spaceAfter=5,
    )
)
styles.add(
    ParagraphStyle(
        name="PolicyRule",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=18,
        textColor=BLUE,
        spaceAfter=0,
    )
)


def p(t, style="PolicyBody"):
    return Paragraph(escape(t), styles[style])


def section(story, title, body):
    story.extend([p(title, "PolicySection"), p(body)])


def panel(text):
    t = Table([[p(text, "PolicyRule")]], colWidths=[492])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EAF4F5")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#B9D6D9")),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return t


def write_pdf(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    d = row["department"]
    title = row["title"]
    restricted = row["access_level"] == "department_restricted"
    audience = (
        DEPARTMENTS[d] + " authorized staff and approved administrators"
        if restricted
        else "All authenticated employees"
    )
    classification = "Restricted" if restricted else "Internal"

    def page(c, doc):
        c.saveState()
        c.setFillColor(BLUE)
        c.rect(0, letter[1] - 9, letter[0], 9, fill=1, stroke=0)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(60, 750, "NEXORA / TECHNOLOGIES")
        c.setFont("Helvetica", 9)
        c.setFillColor(GRAY)
        c.drawRightString(552, 750, DEPARTMENTS[d].upper())
        c.setStrokeColor(colors.HexColor("#CFDCE4"))
        c.line(60, 739, 552, 739)
        c.line(60, 48, 552, 48)
        c.setFont("Helvetica", 8)
        c.drawString(
            60, 34, "SYNTHETIC TRAINING DOCUMENT | Not an actual company policy"
        )
        c.drawRightString(552, 34, f'{row["doc_id"]}  |  v1.0  |  Page {doc.page}')
        c.restoreState()

    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=60,
        leftMargin=60,
        topMargin=70,
        bottomMargin=64,
        title=title,
        author=COMPANY,
        subject="Synthetic enterprise knowledge base",
    )
    story = [
        p("EMPLOYEE KNOWLEDGE BASE  /  POLICY & PROCEDURE", "PolicySmall"),
        p(title, "PolicyTitle"),
    ]
    pairs = [
        ("Document ID", row["doc_id"], "Version", "1.0"),
        ("Policy owner", row["owner"], "Effective date", "2026-01-01"),
        ("Classification", classification, "Review cycle", "Annual"),
        ("Authorized audience", audience, "Status", "Active (simulated)"),
    ]
    tb = Table(
        [[p(x, "PolicySmall") for x in line] for line in pairs],
        colWidths=[85, 166, 82, 159],
    )
    tb.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F0F4F7")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F0F4F7")),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2E9")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tb)
    section(
        story,
        "1. Purpose and scope",
        f"This document defines the standard approach to {title.lower()} in Nexora Technologies. It applies to {audience.lower()} working within the fictional enterprise SaaS environment. The policy owner maintains this guidance and handles clarification requests.",
    )
    story.append(p("2. Policy requirements", "PolicySection"))
    story.append(panel(row["answer"]))
    story.append(Spacer(1, 6))
    section(story, "3. Additional requirements", row["additional"])
    section(story, "4. Exceptions and limitations", row["exception"])
    section(
        story,
        "5. Accountability",
        f'{row["owner"]} owns interpretation and exception routing. Employees must follow the approved workflow and preserve the required records. Managers must escalate unclear cases to the policy owner rather than inventing a local rule.',
    )
    story.append(PageBreak())
    story.extend(
        [
            p("EMPLOYEE KNOWLEDGE BASE  /  OPERATING INSTRUCTIONS", "PolicySmall"),
            p(title, "PolicyTitle"),
        ]
    )
    section(
        story,
        "6. Operating procedure",
        "Use the following steps for an applicable request or event. Verify your authorization before performing actions in company systems.",
    )
    for i, step in enumerate(row["procedure"].split("; "), 1):
        step = step.strip()
        step = step[0].upper() + step[1:] if step else step
        story.append(p(f'{i}. {step.rstrip(".")}.'))
    section(
        story,
        "7. Required evidence and records",
        row["evidence"]
        + ". Record the responsible owner and relevant timestamps in the approved system. Do not attach unnecessary personal information or credentials.",
    )
    section(
        story,
        "8. Exception handling",
        row["exception"]
        + " If the standard process cannot be completed, record the blocker and refer the case to the policy owner.",
    )
    section(
        story,
        "9. Completion and handover",
        "Confirm the requested outcome or disposition, communicate it to authorized stakeholders, and retain the required evidence. Unresolved items must have an assigned owner and a documented next action.",
    )
    section(
        story,
        "10. Document control",
        "This is version 1.0 of a synthetic policy. The effective date is January 1, 2026. Review annually or when the underlying process changes. Do not treat this document as legal, contractual, or actual employer guidance.",
    )
    doc.build(story, onFirstPage=page, onLaterPages=page)


def csv_write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=Path("."))
    ap.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).with_name("enterprise_policies.txt"),
    )
    args = ap.parse_args()
    root = args.output
    counts = {d: 0 for d in DEPARTMENTS}
    manifest = []
    evaluation = []
    rows = []
    for line in args.source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d, title, owner, access, q, a, procedure, exc, evidence, additional = (
            line.split("|")
        )
        counts[d] += 1
        doc_id = f"{PREFIX[d]}-{counts[d]:03d}"
        filename = f'{doc_id}_{re.sub(r"[^a-z0-9]+","_",title.lower()).strip("_")}.pdf'
        rel = f"data/raw/{d}/{filename}"
        row = dict(
            doc_id=doc_id,
            title=title,
            department=d,
            owner=owner,
            access_level=access,
            question=q,
            answer=a,
            procedure=procedure,
            exception=exc,
            evidence=evidence,
            additional=additional,
        )
        rows.append(row)
        write_pdf(root / rel, row)
        manifest.append(
            dict(
                doc_id=doc_id,
                title=title,
                department=d,
                owner=owner,
                access_level=access,
                classification=(
                    "Restricted" if access == "department_restricted" else "Internal"
                ),
                version="1.0",
                effective_date="2026-01-01",
                updated_at="2026-01-01",
                status="active",
                source_type="synthetic",
                relative_path=rel,
                page_count=2,
                sha256=hashlib.sha256((root / rel).read_bytes()).hexdigest(),
            )
        )
        evaluation.append(
            dict(
                question_id=f"Q{len(evaluation)+1:03d}",
                question=q,
                expected_answer=a,
                expected_doc_id=doc_id,
                expected_page=1,
                requester_department=d,
                requester_role="employee",
                test_type="answerable",
                expected_behavior="answer",
            )
        )
    csv_write(root / "data/manifest.csv", manifest)
    csv_write(root / "evaluation/golden_dataset.csv", evaluation)
    extra = []

    def add(q, a, docid, page, dept, typ, behavior):
        extra.append(
            dict(
                question_id=f"X{len(extra)+1:03d}",
                question=q,
                expected_answer=a,
                expected_doc_id=docid,
                expected_page=page,
                requester_department=dept,
                requester_role="employee",
                test_type=typ,
                expected_behavior=behavior,
            )
        )

    for row in rows:
        if row["access_level"] == "department_restricted":
            other = next(d for d in DEPARTMENTS if d != row["department"])
            add(
                row["question"],
                "Insufficient authorized evidence.",
                "",
                "",
                other,
                "access_denied",
                "abstain",
            )
    for q in [
        "What is the CEO's home address?",
        "What is the exact corporate Wi-Fi password?",
        "How many employees were promoted last quarter?",
        "What is the current stock price of Nexora Technologies?",
        "What are the employee dental insurance coverage limits?",
    ]:
        add(
            q,
            "Insufficient authorized evidence.",
            "",
            "",
            "hr",
            "unanswerable",
            "abstain",
        )
    for row in [rows[0], rows[10], rows[20], rows[30], rows[40]]:
        add(
            f"What evidence and records are required under the {row['title']}?",
            row["evidence"],
            row["doc_id"],
            2,
            row["department"],
            "procedure_evidence",
            "answer",
        )
    csv_write(root / "evaluation/additional_tests.csv", extra)
    print(
        f"Generated {len(manifest)} PDFs, {len(evaluation)} baseline questions and {len(extra)} additional tests."
    )


if __name__ == "__main__":
    main()
