from __future__ import annotations

import html
from pathlib import Path
from typing import Any

import streamlit as st


MARK = '<span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>'


def inject_styles() -> None:
    st.html(Path(__file__).with_name("style.css"))


def workspace_brand() -> None:
    st.html(
        f'<div class="workspace-brand">{MARK}<div><strong>Institute Assistant</strong>'
        '<span>CHARUSAT</span></div></div>'
    )


def role_badge(role: str) -> str:
    safe_role = role if role in {"admin", "faculty", "student"} else "student"
    return f'<span class="role-badge role-{safe_role}">{safe_role}</span>'


def initials(email: str | None) -> str:
    value = (email or "U").split("@", 1)[0].replace(".", " ").replace("_", " ")
    parts = value.split()
    return "".join(part[0] for part in parts[:2]).upper() or "U"


def page_header(label: str, title: str, subtitle: str) -> None:
    st.html(
        '<div class="page-heading">'
        f'<div class="eyebrow">{html.escape(label)}</div>'
        f'<h1>{html.escape(title)}</h1>'
        f'<p>{html.escape(subtitle)}</p></div>'
    )


def stat_card(label: str, value: Any, icon: str) -> None:
    st.html(
        f'<div class="stat-card"><span aria-hidden="true" class="stat-icon">{html.escape(icon)}</span>'
        f'<div class="stat-value">{html.escape(str(value))}</div>'
        f'<div class="stat-label">{html.escape(label)}</div></div>'
    )
