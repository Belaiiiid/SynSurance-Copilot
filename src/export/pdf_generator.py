"""Generateur de rapports PDF"""
from fpdf import FPDF
from datetime import datetime
import os


class ClaimsPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
    
    def header(self):
        self.set_fill_color(6, 78, 59)
        self.rect(0, 0, 210, 25, 'F')
        self.set_text_color(255, 255, 255)
        self.set_font('Helvetica', 'B', 14)
        self.ln(8)
        self.cell(0, 8, 'Smart Claims Copilot - Rapport', align='C', ln=True)
        self.set_text_color(0, 0, 0)
        self.ln(12)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self. page_no()}', align='C')

    def section(self, title):
        self.ln(5)
        self.set_font('Helvetica', 'B', 10)
        self.set_fill_color(240, 253, 244)
        self.cell(0, 7, self.clean(title), fill=True, ln=True)
        self.ln(3)

    def field(self, label, value):
        self.set_font('Helvetica', 'B', 9)
        self.cell(40, 5, self.clean(label) + ":", ln=False)
        self.set_font('Helvetica', '', 9)
        clean_val = self.clean(str(value) if value else "N/A")
        self.cell(0, 5, clean_val[: 80], ln=True)

    def item(self, text):
        self.set_font('Helvetica', '', 9)
        clean_text = self. clean(str(text))[: 100]
        self.cell(0, 5, "  - " + clean_text, ln=True)
    
    def paragraph(self, text):
        self.set_font('Helvetica', '', 9)
        clean_text = self. clean(str(text))
        lines = [clean_text[i:i+90] for i in range(0, len(clean_text), 90)]
        for line in lines[: 10]: 
            self.cell(0, 5, line, ln=True)
    
    def clean(self, text):
        if not text: 
            return ""
        result = ""
        for c in str(text):
            if ord(c) < 256:
                result += c
        return result. strip()


def generate_claim_pdf(result, output_path=None):
    pdf = ClaimsPDF()
    pdf.add_page()
    
    claim = result.claim_draft
    triage = result.triage
    
    # Resume
    pdf. section("RESUME")
    pdf.field("Urgence", triage. urgency.upper())
    pdf.field("Priorite", f"P{triage.priority}")
    pdf.field("Qualite", f"{result.quality_report.quality_score}%")
    pdf.field("PII detectees", str(result.privacy_report.pii_detected_count))
    
    # Infos
    pdf.section("INFORMATIONS DU SINISTRE")
    pdf.field("Categorie", claim. incident_category)
    pdf.field("Date", claim.incident_date)
    pdf.field("Lieu", claim.incident_location_context)
    pdf.field("Cause", claim.suspected_cause)
    
    # Dommages
    if claim.damages:
        pdf. section("DOMMAGES CONSTATES")
        for d in claim.damages[: 5]:
            pdf.item(d)
    
    # Triage
    pdf.section("ANALYSE DE TRIAGE")
    pdf.field("Niveau", triage.urgency.upper())
    pdf.field("Severite", triage.severity.upper())
    pdf.field("Priorite", f"P{triage.priority}")
    
    # Documents
    pdf. section("DOCUMENTS REQUIS")
    for d in result. checklist.required_documents[:5]: 
        pdf.item(d)
    
    # Actions
    pdf.section("ACTIONS IMMEDIATES")
    for a in result.checklist.immediate_actions[:5]:
        pdf.item(a)
    
    # Message
    pdf.section("MESSAGE CLIENT")
    pdf.paragraph(result.customer_message)
    
    # Save
    if not output_path:
        os. makedirs("exports", exist_ok=True)
        output_path = f"exports/sinistre_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    pdf.output(output_path)
    return output_path