# Synthetic Inbound Data Assets for Data Ingestion Pipeline Ingestion Test
synthetic_leads_dataset = [
    {
        "id": "LEAD_001",
        "description": "Standard US Enterprise Account (Happy Path)",
        "raw_text": (
            "Hey team, I'm Alex, the VP of Growth at AcmeCorp (alex@acme.com). "
            "We are looking to scale our data operations by next quarter. Budget is "
            "around $45000, but we need to ensure compliance with European standards like GDPR."
        )
    },
    {
        "id": "LEAD_002",
        "description": "Standard Mid-Market Account (Happy Path)",
        "raw_text": (
            "Hello, this is Sarah from StarkIndustries (sarah.s@stark.com). We want to ingest "
            "our client interaction logs into a clean analytics dashboard. Our allocated budget "
            "is $25000. No special regulatory compliance constraints are needed for this phase."
        )
    },
    {
        "id": "LEAD_003",
        "description": "Cross-Border Compliance Trigger (Happy Path)",
        "raw_text": (
            "Greetings! Marcus here representing CyberDyne Systems (marcus@cyberdyne.io). "
            "We have an immediate need to parse healthcare telemetry logs. Our strict budget is "
            "exactly $85000. Due to the sensitive nature of our dataset, we must guarantee total "
            "adherence to CCPA and SOC2 validation rules."
        )
    },
    {
        "id": "LEAD_004",
        "description": "International Currency Ingestion Failure (The Tipping Point)",
        "raw_text": (
            "Hallo Ingestion-Team, ich bin Hans von ZeitGeist GmbH (hans@zeitgeist.de). Wir "
            "müssen unstrukturierte Verträge analysieren und in Tabellen konvertieren. Unser Budget "
            "liegt bei 40000 €. Da wir in Europa agieren, ist die Einhaltung der DSGVO (GDPR) absolut zwingend."
        )
    }
]