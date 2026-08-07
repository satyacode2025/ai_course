from pathlib import Path

import httpx
from fasthtml.common import (
    H1, H3, A, Button, Details, Div, Form, Hr, Img, Input, P,
    Script, Span, Style, Summary, Title, serve,
    fast_app,
)

API_BASE = "http://127.0.0.1:8000"
HIPPO_SVG = Path(__file__).parent / "hippo.svg"

app, rt = fast_app()

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

STYLES = Style("""
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f5f3fa;
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}
#header {
    background: #6b5b95;
    color: #f5f3fa;
    padding: 10px 14px;
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
}
#header img { width: 40px; height: 40px; }
#header-text h1 { font-size: 15px; font-weight: 700; }
#header-text p  { font-size: 11px; opacity: 0.8; margin-top: 1px; }
#chat-history {
    flex: 1;
    overflow-y: auto;
    padding: 12px 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
}
.bubble-wrap-user  { display: flex; justify-content: flex-end; }
.bubble-wrap-hippo { display: flex; justify-content: flex-start; }
.bubble {
    border-radius: 12px;
    padding: 8px 12px;
    max-width: 85%;
    font-size: 13px;
    line-height: 1.45;
    word-break: break-word;
}
.bubble-user  { background: #6b5b95; color: #f5f3fa; }
.bubble-hippo { background: #e8e4f0; color: #2d2040; }
details { margin-top: 6px; }
summary {
    font-size: 11px;
    color: #6b5b95;
    cursor: pointer;
    user-select: none;
}
.source-item {
    font-size: 11px;
    color: #555;
    padding: 3px 0;
    border-bottom: 1px solid #d8d0ee;
}
#footer {
    border-top: 1px solid #d8d0ee;
    padding: 10px;
    background: #f5f3fa;
    flex-shrink: 0;
}
#chat-form {
    display: flex;
    gap: 6px;
    margin-bottom: 6px;
}
#question {
    flex: 1;
    border: 1px solid #9b89b8;
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 13px;
    outline: none;
    background: #fff;
}
#question:focus { border-color: #6b5b95; }
#ask-btn {
    background: #6b5b95;
    color: #fff;
    border: none;
    border-radius: 8px;
    padding: 7px 14px;
    cursor: pointer;
    font-size: 13px;
    font-weight: 600;
}
#ask-btn:hover { background: #5a4a80; }
#reindex-row { display: flex; align-items: center; gap: 8px; }
#reindex-btn {
    background: none;
    border: 1px solid #9b89b8;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    color: #6b5b95;
    cursor: pointer;
}
#reindex-btn:hover { background: #e8e4f0; }
#reindex-status { font-size: 11px; color: #6b5b95; }
.thinking { font-style: italic; opacity: 0.6; font-size: 12px; }
""")

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@rt("/")
def get():
    hippo_img = Img(src="/hippo.svg", alt="Hippo") if not HIPPO_SVG.exists() else \
                Img(src="/hippo.svg", alt="Hippo")
    return (
        Title("Hippo"),
        STYLES,
        Div(
            Div(
                Img(src="/hippo.svg", alt="Hippo"),
                Div(
                    H1("Hippo"),
                    P("Ask me about your docs"),
                    id="header-text",
                ),
                id="header",
            ),
            Div(id="chat-history"),
            Div(
                Form(
                    Input(
                        type="text",
                        id="question",
                        name="question",
                        placeholder="Ask a question…",
                        autocomplete="off",
                    ),
                    Button("▶", id="ask-btn", type="submit"),
                    id="chat-form",
                    hx_post="/chat",
                    hx_target="#chat-history",
                    hx_swap="beforeend",
                    **{"hx-on::after-request": "this.reset(); document.getElementById('question').focus()"},
                ),
                Div(
                    Button("↺ Re-index docs/", id="reindex-btn",
                           hx_post="/reindex",
                           hx_target="#reindex-status",
                           hx_swap="innerHTML"),
                    Span("", id="reindex-status"),
                    id="reindex-row",
                ),
                id="footer",
            ),
            style="display:flex;flex-direction:column;height:100vh;",
        ),
        Script("document.getElementById('question').focus();"),
    )


@rt("/hippo.svg")
def get_svg():
    from starlette.responses import FileResponse
    return FileResponse(str(HIPPO_SVG), media_type="image/svg+xml")


@rt("/chat", methods=["POST"])
async def chat(question: str):
    if not question.strip():
        return ""
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(f"{API_BASE}/query", json={"question": question})
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        data = {"answer": f"⚠️ Could not reach the RAG backend: {e}", "sources": []}

    source_items = [
        Div(
            Span(f"📄 {s['file']}", style="font-weight:600"),
            Span(f" · chunk {s['chunk_index']}"),
            P(s["preview"] + "…", style="color:#777;margin-top:2px"),
            cls="source-item",
        )
        for s in data.get("sources", [])
    ]

    sources_block = Details(
        Summary(f"Sources ({len(source_items)})"),
        *source_items,
    ) if source_items else ""

    return (
        Div(Div(question, cls="bubble bubble-user"), cls="bubble-wrap-user"),
        Div(
            Div(P(data["answer"]), sources_block, cls="bubble bubble-hippo"),
            cls="bubble-wrap-hippo",
        ),
        Script("var h=document.getElementById('chat-history');h.scrollTop=h.scrollHeight;"),
    )


@rt("/reindex", methods=["POST"])
async def reindex():
    try:
        async with httpx.AsyncClient(timeout=300) as client:
            resp = await client.post(f"{API_BASE}/reindex")
            resp.raise_for_status()
            data = resp.json()
        return Span(f"✓ {data['chunk_count']} chunks indexed")
    except Exception as e:
        return Span(f"⚠️ {e}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    serve(host="127.0.0.1", port=5001, reload=False)
