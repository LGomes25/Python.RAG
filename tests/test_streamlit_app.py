from pathlib import Path
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest


def test_chat_exibe_detalhe_http_do_agente_e_usa_timeout_limitado() -> None:
    response = requests.Response()
    response.status_code = 503
    response.url = "http://localhost:8000/chat"
    response.headers["Content-Type"] = "application/json"
    response._content = b'{"detail":"Falha na API Gemini: 503 UNAVAILABLE"}'
    app_path = Path(__file__).resolve().parents[1] / "src" / "streamlit_app.py"

    with patch("requests.post", return_value=response) as post:
        app = AppTest.from_file(str(app_path)).run()
        app.chat_input[0].set_value("teste sintético").run()

    assert not app.exception
    assert any("Falha na API Gemini" in str(node.value) for node in app.markdown)
    assert post.call_args.kwargs["timeout"] == (5, 180)
