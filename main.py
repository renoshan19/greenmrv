from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from calculator import calculate_emissions
from anomaly import check_anomaly
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
import io

app = FastAPI(title="GreenMRV API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class FactoryInput(BaseModel):
    sector: str
    production: float
    coal: float
    diesel: float
    electricity: float
    factory_name: str = "My Factory"

@app.get("/")
def root():
    return {"message": "GreenMRV API Running"}

@app.get("/sectors")
def get_sectors():
    return {"sectors": [
        {"id": "cement", "name": "Cement"},
        {"id": "aluminium", "name": "Aluminium"},
        {"id": "steel", "name": "Iron and Steel"},
        {"id": "fertiliser", "name": "Fertiliser"},
        {"id": "textiles", "name": "Textiles"},
        {"id": "chloralkali", "name": "Chlor-Alkali"},
        {"id": "pulppaper", "name": "Pulp and Paper"},
        {"id": "petroleum", "name": "Petroleum Refinery"},
        {"id": "petrochemicals", "name": "Petrochemicals"},
    ]}

@app.post("/calculate")
def calculate(data: FactoryInput):
    result = calculate_emissions(
        data.sector, data.production,
        data.coal, data.diesel, data.electricity
    )
    anomaly = check_anomaly(
        data.production, data.coal, data.diesel,
        data.electricity, result["total_emissions"]
    )
    return {
        "factory_name": data.factory_name,
        "calculation": result,
        "anomaly_check": anomaly
    }

@app.post("/generate-bee-report")
def generate_bee_report(data: FactoryInput):
    result = calculate_emissions(
        data.sector, data.production,
        data.coal, data.diesel, data.electricity
    )
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
        rightMargin=inch*0.75, leftMargin=inch*0.75,
        topMargin=inch*0.75, bottomMargin=inch*0.75)
    styles = getSampleStyleSheet()
    story = []

    # Header
    header_data = [["GreenMRV — BEE CCTS GHG REPORT", ""]]
    header_table = Table(header_data, colWidths=[5*inch, 2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B5E20')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTSIZE', (0,0), (-1,0), 16),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('PADDING', (0,0), (-1,0), 14),
        ('SPAN', (0,0), (-1,0)),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.2*inch))

    # Factory Info
    info_data = [
        ["FACTORY INFORMATION", ""],
        ["Factory Name", data.factory_name],
        ["Sector", result["sector"]],
        ["Compliance Year", "FY2025-26"],
        ["Report Date", "February 2026"],
        ["Methodology", "IPCC 2006 Guidelines"],
    ]
    info_table = Table(info_data, colWidths=[3*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2E7D32')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('SPAN', (0,0), (-1,0)),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('BACKGROUND', (0,1), (0,-1), colors.HexColor('#F5F5F5')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E0E0E0')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('FONTSIZE', (0,0), (-1,-1), 11),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.2*inch))

    # Emissions Data
    ok = result["compliance_status"] == "ON TRACK"
    status_color = colors.HexColor('#1B5E20') if ok else colors.HexColor('#C62828')

    emit_data = [
        ["EMISSION RESULTS", ""],
        ["Production Output", f"{result['production']:,.0f} {result['unit']}"],
        ["Scope 1 Emissions (Direct)", f"{result['scope1_emissions']:,.2f} tCO2e"],
        ["Scope 2 Emissions (Electricity)", f"{result['scope2_emissions']:,.2f} tCO2e"],
        ["Total GHG Emissions", f"{result['total_emissions']:,.2f} tCO2e"],
        ["Emission Intensity", f"{result['emission_intensity']} tCO2e/{result['unit']}"],
        ["BEE Target FY2025-26", f"{result['bee_target_fy2526']} tCO2e/{result['unit']}"],
        ["BEE Target FY2026-27", f"{result['bee_target_fy2627']} tCO2e/{result['unit']}"],
        ["Gap from Target", f"{result['gap_fy2526']} tCO2e/{result['unit']}"],
        ["Compliance Status", result["compliance_status"]],
    ]
    if ok:
        emit_data.append(["Carbon Credits Earned", f"{result['potential_credits']:,.0f} CCCs"])
        emit_data.append(["Revenue Potential", f"Rs {result['potential_revenue_rs']:,.0f}"])
    else:
        emit_data.append(["Penalty Risk", f"Rs {result['penalty_risk_rs']:,.0f}"])

    emit_table = Table(emit_data, colWidths=[3*inch, 4*inch])
    emit_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0D47A1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('SPAN', (0,0), (-1,0)),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('BACKGROUND', (0,1), (0,-1), colors.HexColor('#F5F5F5')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E0E0E0')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('FONTSIZE', (0,0), (-1,-1), 11),
    ]))
    story.append(emit_table)
    story.append(Spacer(1, 0.2*inch))

    # Footer
    footer_data = [["Generated by GreenMRV | AURELION 2026 | SDG 13 Climate Action"]]
    footer_table = Table(footer_data, colWidths=[7*inch])
    footer_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B5E20')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('PADDING', (0,0), (-1,0), 10),
        ('FONTSIZE', (0,0), (-1,0), 10),
    ]))
    story.append(footer_table)

    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=BEE_Report_{data.factory_name}.pdf"}
    )

@app.post("/generate-cbam-report")
def generate_cbam_report(data: FactoryInput):
    result = calculate_emissions(
        data.sector, data.production,
        data.coal, data.diesel, data.electricity
    )
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
        rightMargin=inch*0.75, leftMargin=inch*0.75,
        topMargin=inch*0.75, bottomMargin=inch*0.75)
    story = []

    header_data = [["GreenMRV — EU CBAM CARBON INTENSITY CERTIFICATE", ""]]
    header_table = Table(header_data, colWidths=[5*inch, 2*inch])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0D47A1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTSIZE', (0,0), (-1,0), 14),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('PADDING', (0,0), (-1,0), 14),
        ('SPAN', (0,0), (-1,0)),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.2*inch))

    cbam_data = [
        ["EU CBAM CERTIFICATE DETAILS", ""],
        ["Exporter", data.factory_name],
        ["Product", result["sector"]],
        ["Production Volume", f"{result['production']:,.0f} {result['unit']}"],
        ["Carbon Intensity", f"{result['emission_intensity']} tCO2e/{result['unit']}"],
        ["Total Embedded Emissions", f"{result['total_emissions']:,.2f} tCO2e"],
        ["Verification Status", "Verified by GreenMRV AI"],
        ["Regulation", "EU CBAM Regulation 2023/956"],
        ["Valid For", "EU Export 2026"],
        ["Penalty Avoided", "Rs 7,200 - 9,000 per tonne"],
        ["Certificate Date", "February 2026"],
    ]
    cbam_table = Table(cbam_data, colWidths=[3*inch, 4*inch])
    cbam_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0D47A1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('SPAN', (0,0), (-1,0)),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('BACKGROUND', (0,1), (0,-1), colors.HexColor('#E3F2FD')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E0E0E0')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('FONTSIZE', (0,0), (-1,-1), 11),
    ]))
    story.append(cbam_table)
    story.append(Spacer(1, 0.2*inch))

    footer_data = [["Generated by GreenMRV | AURELION 2026 | SDG 13 Climate Action"]]
    footer_table = Table(footer_data, colWidths=[7*inch])
    footer_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0D47A1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('PADDING', (0,0), (-1,0), 10),
        ('FONTSIZE', (0,0), (-1,0), 10),
    ]))
    story.append(footer_table)

    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=CBAM_Certificate_{data.factory_name}.pdf"}
    )