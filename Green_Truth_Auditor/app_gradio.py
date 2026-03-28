"""Professional Gradio website-style UI for the Green Truth Auditor."""
import os
import re
import tempfile
import gradio as gr
import matplotlib.pyplot as plt

from model import classify_sentence
from utils import (
    detect_buzzwords,
    detect_evidence,
    calculate_score,
    has_numbers,
    get_risk_color,
    get_risk_label,
)
from scraper import scrape_text
from rag import check_brand_certification
from knowledge_graph import validate_claim
from history import save_history, get_history


def build_score_chart(labels, scores, title):
    fig, ax = plt.subplots(figsize=(8, 4))
    colors = ["#4CAF50" if score >= 70 else "#FFB300" if score >= 50 else "#F44336" for score in scores]
    ax.bar(range(len(scores)), scores, color=colors, edgecolor="#ffffff", linewidth=0.6)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_title(title, color="#2c3e50", pad=14)
    ax.set_ylabel("Score", color="#34495e")
    ax.set_xlabel("Item", color="#34495e")
    ax.grid(axis="y", linestyle="--", alpha=0.25)
    fig.tight_layout()
    fig.patch.set_facecolor("#f4f7fc")
    return fig


def build_metric_card(title, value, color, icon):
    return (
        f"<div style='padding:18px; border-radius:20px; border:1px solid {color}; background:#ffffff; box-shadow:0 14px 40px rgba(0,0,0,0.08); min-width:170px; min-height:110px;'>"
        f"<div style='font-size:12px; color:#6b7280; margin-bottom:8px;'>{title}</div>"
        f"<div style='font-size:28px; font-weight:700; color:{color};'>{icon} {value}</div>"
        f"</div>"
    )


def build_risk_card(score):
    color = get_risk_color(score)
    label = get_risk_label(score)
    return (
        f"<div style='padding:20px; border-radius:24px; background:linear-gradient(135deg, {color}22 0%, {color}15 100%); border:1px solid {color};'>"
        f"<div style='font-size:14px; color:{color}; font-weight:700; margin-bottom:10px;'>RISK VERDICT</div>"
        f"<div style='font-size:32px; font-weight:800; color:{color}; margin-bottom:8px;'>{label}</div>"
        f"<div style='font-size:14px; color:#334155;'>A lower truth score means higher greenwashing risk.</div>"
        f"</div>"
    )


def build_progress_bar(score):
    color = get_risk_color(score)
    return (
        f"<div style='margin-top:18px;'>"
        f"<div style='font-size:14px; color:#334155; margin-bottom:8px;'>Overall truth score</div>"
        f"<div style='background:#e2e8f0; border-radius:999px; height:22px; position:relative;'>"
        f"<div style='width:{score}%; background:{color}; border-radius:999px; height:100%; transition:width 0.5s ease;'></div>"
        f"<div style='position:absolute; top:0; left:calc({score}% - 42px); width:42px; text-align:center; color:#fff; font-weight:700; font-size:12px;'>{score}%</div>"
        f"</div>"
        f"</div>"
    )


def build_explanation_html(sentence_details, cert):
    insights = []
    if cert == "Not Found":
        insights.append("No trusted certification detected, raising the risk of greenwashing.")
    if any(detail["classification"] == "unsubstantiated claim" for detail in sentence_details):
        insights.append("The text contains vague sustainability claims without measurable proof.")
    if any(detail["classification"] == "marketing fluff" for detail in sentence_details):
        insights.append("Some statements appear to be fluff marketing rather than evidence-based claims.")
    if any(detail["buzzwords"] for detail in sentence_details):
        insights.append("Marketing buzzwords were detected, which often correlate with greenwashing risk.")
    if any(detail["evidence"] for detail in sentence_details):
        insights.append("Evidence-related terms were found, which improves the score.")
    if not insights:
        insights.append("This text appears clear and backed by evidence.")

    items = "".join([f"<li style='margin-bottom:10px;color:#102a43;font-size:15px;'>{item}</li>" for item in insights])
    return (
        "<div style='padding:20px; border-radius:24px; background:#ffffff; border:1px solid #D7E8FF; box-shadow:0 14px 40px rgba(0,0,0,0.06);'>"
        "<div style='font-size:18px; font-weight:700; color:#0f172a; margin-bottom:12px;'>Insight Summary</div>"
        f"<ul style='margin:0; padding-left:20px; color:#102a43; line-height:1.8;'>{items}</ul>"
        "</div>"
    )


def render_summary_html(avg_score, cert, evidence_summary, sentence_count, buzzword_count):
    cards = (
        build_metric_card("Truth Score", f"{avg_score}/100", "#1E88E5", "✔️") +
        build_metric_card("Certification", cert, "#2E7D32" if cert != "Not Found" else "#B71C1C", "🏅") +
        build_metric_card("Evidence signals", evidence_summary, "#5E35B1", "🧾") +
        build_metric_card("Buzzword count", buzzword_count, "#F9A825", "💬")
    )

    return (
        "<div style='display:grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap:16px; margin-bottom:20px;'>"
        f"{cards}"
        "</div>"
    )


def analyze_text(text, url, save=True):
    if url.strip():
        text = scrape_text(url)

    sentences = [s.strip() for s in re.split(r"[\.\n]+", text) if s.strip()]
    sentence_details = []
    scores = []
    total_score = 0
    all_evidence = set()
    buzzword_count = 0
    cert = check_brand_certification(text)

    for sentence in sentences:
        buzz = detect_buzzwords(sentence)
        evidence = detect_evidence(sentence)
        classification = classify_sentence(sentence)
        has_data = has_numbers(sentence)
        valid_claim = validate_claim(sentence, cert)

        score = calculate_score(buzz, classification, cert, has_data, evidence, valid_claim)
        sentence_details.append({
            "sentence": sentence,
            "classification": classification,
            "score": score,
            "certification": cert,
            "valid_claim": valid_claim,
            "buzzwords": buzz,
            "evidence": evidence,
        })

        scores.append(score)
        total_score += score
        all_evidence.update(evidence)
        buzzword_count += len(buzz)

    avg_score = round(total_score / len(scores), 1) if scores else 0
    risk_html = build_risk_card(avg_score)
    progress_html = build_progress_bar(avg_score)

    if save:
        save_history(text, avg_score, get_risk_label(avg_score))

    summary_html = render_summary_html(
        avg_score,
        cert,
        ", ".join(sorted(all_evidence)) if all_evidence else "None",
        len(sentences),
        buzzword_count,
    )

    explanation_html = build_explanation_html(sentence_details, cert)

    detail_text = "\n\n".join([
        f"Sentence {idx+1}: {detail['sentence']}\n"
        f"- Classification: {detail['classification']}\n"
        f"- Score: {detail['score']}\n"
        f"- Certification: {detail['certification']}\n"
        f"- Valid Claim: {detail['valid_claim']}\n"
        f"- Buzzwords: {', '.join(detail['buzzwords']) or 'None'}\n"
        f"- Evidence: {', '.join(detail['evidence']) or 'None'}"
        for idx, detail in enumerate(sentence_details)
    ])

    return summary_html, risk_html, progress_html, explanation_html, detail_text, avg_score


def analyze(text, url):
    summary_html, risk_html, progress_html, explanation_html, details, _ = analyze_text(text, url, save=True)
    return summary_html, risk_html, progress_html, explanation_html, details


def generate_report(text, url):
    _, _, _, _, detail_text, avg_score = analyze_text(text, url, save=False)
    report_lines = [
        "Green Truth Auditor Report",
        "==============================",
        f"Source URL: {url or 'No URL provided'}",
        f"Overall truth score: {avg_score}/100",
        f"Risk label: {get_risk_label(avg_score)}",
        "",
        "Sentence-level Analysis:",
        detail_text,
    ]
    report_content = "\n".join(report_lines)
    tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8")
    tmp_file.write(report_content)
    tmp_file.close()
    return tmp_file.name


def load_sample_one():
    return (
        "Our new eco-friendly detergent uses biodegradable ingredients, plant-based surfactants, "
        "and reduces water usage by 50%."
    )


def load_sample_two():
    return (
        "This skincare brand offers green beauty with sustainable packaging, clean formulas, "
        "and carbon-neutral shipping."
    )


def compare(text1, text2):
    summary1, risk1, progress1, explanation1, _, score1 = analyze_text(text1, "", save=False)
    summary2, risk2, progress2, explanation2, _, score2 = analyze_text(text2, "", save=False)
    compare_html = (
        "<div style='display:grid; grid-template-columns:1fr 1fr; gap:18px;'>"
        f"<div style='padding:18px; border-radius:24px; background:#ffffff; border:1px solid #E3EAF2; box-shadow:0 14px 40px rgba(15,23,42,0.08);'>{summary1}{risk1}{progress1}{explanation1}</div>"
        f"<div style='padding:18px; border-radius:24px; background:#ffffff; border:1px solid #E3EAF2; box-shadow:0 14px 40px rgba(15,23,42,0.08);'>{summary2}{risk2}{progress2}{explanation2}</div>"
        "</div>"
    )
    return compare_html


def show_history():
    history = get_history()
    output = ""

    for idx, h in enumerate(history):
        output += f"Entry {idx+1}: {h['input']} → Score: {h['score']} ({h['risk']})\n"

    return output


hero_html = """
<div style='background: linear-gradient(135deg, #1D4ED8, #14B8A6); border-radius:24px; padding:36px; color:#ffffff; margin-bottom:24px; box-shadow:0 20px 60px rgba(15,23,42,0.18);'>
  <div style='display:flex; flex-wrap:wrap; align-items:center; gap:24px;'>
    <div style='flex:1; min-width:280px;'>
      <div style='font-size:42px; font-weight:800; line-height:1.05; margin-bottom:16px;'>Green Truth Auditor</div>
      <div style='font-size:18px; color:rgba(255,255,255,0.88); margin-bottom:24px;'>Modern greenwashing detection for product claims, with visual audit scorecards, evidence insights, and professional presentation.</div>
      <div style='display:flex; flex-wrap:wrap; gap:12px;'>
        <span style='background:#ffffff22; color:#ffffff; padding:10px 16px; border-radius:999px; font-weight:700;'>Dashboard</span>
        <span style='background:#ffffff22; color:#ffffff; padding:10px 16px; border-radius:999px; font-weight:700;'>Insight cards</span>
        <span style='background:#ffffff22; color:#ffffff; padding:10px 16px; border-radius:999px; font-weight:700;'>Comparison mode</span>
      </div>
    </div>
    <div style='min-width:200px; width:220px;'>
      <img src='https://img.icons8.com/external-flaticons-flat-flat-icons/64/ffffff/external-ecology-ecology-flaticons-flat-flat-icons-2.png' alt='Eco audit' style='width:100%;'/>
    </div>
  </div>
</div>
"""


with gr.Blocks(css='body { background: #edf2fb; font-family: Inter, system-ui, sans-serif; } .gradio-container { max-width: 1400px; margin:auto; padding:24px 18px; } .section-card { border-radius:24px; background:#ffffff; border:1px solid #e2e8f0; box-shadow:0 20px 50px rgba(15,23,42,0.08); padding:24px; }') as demo:
    gr.HTML(hero_html)
    gr.Markdown("### A polished hackathon interface for green claim auditing.")

    with gr.Tab("Analyze Product"):
        with gr.Row():
            with gr.Column(scale=2):
                with gr.Group():
                    gr.Markdown("#### Audit Input")
                    text_input = gr.Textbox(label="Product Description", lines=8, placeholder="Paste product marketing copy, sustainability claims, or ingredient claims here.")
                    url_input = gr.Textbox(label="Product URL", placeholder="Optional website page URL to scrape the claim text")
                    with gr.Row():
                        sample_btn1 = gr.Button("Sample 1: Detergent")
                        sample_btn2 = gr.Button("Sample 2: Skincare")
                    btn = gr.Button("Analyze Now", variant="primary")
            with gr.Column(scale=2):
                with gr.Group():
                    gr.Markdown("#### Audit Summary")
                    result_panel = gr.HTML("<div style='padding:24px; border-radius:24px; background:#f8fafc; border:1px solid #dbeafe;'>"
                                           "<h3 style='margin-top:0; color:#0f172a;'>Audit summary will appear here</h3>"
                                           "</div>")
                with gr.Row():
                    with gr.Column():
                        risk_panel = gr.HTML("<div style='padding:24px; border-radius:24px; background:#f8fafc; border:1px solid #dbeafe;'>"
                                             "<h3 style='margin-top:0; color:#0f172a;'>Risk verdict</h3>"
                                             "<p style='color:#475569;'>Risk results appear here.</p>"
                                             "</div>")
                    with gr.Column():
                        progress_panel = gr.HTML("<div style='padding:24px; border-radius:24px; background:#f8fafc; border:1px solid #dbeafe;'>"
                                                "<h3 style='margin-top:0; color:#0f172a;'>Score meter</h3>"
                                                "<p style='color:#475569;'>A colored score bar shows the overall truth score percentage.</p>"
                                                "</div>")
                with gr.Group():
                    explanation_panel = gr.HTML("<div style='padding:24px; border-radius:24px; background:#f8fafc; border:1px solid #dbeafe;'>"
                                               "<h3 style='margin-top:0; color:#0f172a;'>Explanation</h3>"
                                               "<p style='color:#475569;'>A concise explanation of the audit appears here.</p>"
                                               "</div>")
        with gr.Row():
            with gr.Column(scale=1):
                with gr.Group():
                    gr.Markdown("#### Details")
                    details = gr.Textbox(lines=16, label="Sentence-level Analysis")
                    report_button = gr.Button("Generate Audit Report", variant="secondary")
                    report_file = gr.File(label="Download Audit Report")

        btn.click(analyze, inputs=[text_input, url_input], outputs=[result_panel, risk_panel, progress_panel, explanation_panel, details])
        report_button.click(generate_report, inputs=[text_input, url_input], outputs=[report_file])
        sample_btn1.click(load_sample_one, inputs=[], outputs=[text_input])
        sample_btn2.click(load_sample_two, inputs=[], outputs=[text_input])

    with gr.Tab("Compare Products"):
        with gr.Row():
            with gr.Column(scale=1):
                t1 = gr.Textbox(label="Product 1 Description", lines=6)
                t2 = gr.Textbox(label="Product 2 Description", lines=6)
                btn2 = gr.Button("Compare Now", variant="primary")
            with gr.Column(scale=1):
                compare_output = gr.HTML("<div style='padding:24px; border-radius:24px; background:#f8fafc; border:1px solid #dbeafe;'>"
                                         "<h3 style='margin-top:0; color:#0f172a;'>Comparison results</h3>"
                                         "<p style='color:#475569;'>The comparison summary appears here.</p>"
                                         "</div>")
        btn2.click(compare, inputs=[t1, t2], outputs=[compare_output])

    with gr.Tab("Audit History"):
        with gr.Row():
            with gr.Column(scale=1):
                btn3 = gr.Button("Refresh History")
                history_output = gr.Textbox(lines=12, label="History Log")
        btn3.click(show_history, outputs=[history_output])

    gr.Markdown("---")
    gr.Markdown("Built for hackathon demos with a website-like interface, colored score visuals, and explanation widgets.")

demo.launch()
