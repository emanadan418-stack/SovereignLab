"""Shared UI helpers for all views."""
from __future__ import annotations
import streamlit as st


def page_header(title: str, subtitle: str = "") -> None:
    """Render a consistent page header with the new light palette."""
    sub_html = (
        f'<p style="margin:5px 0 0;color:#7a97a8;font-size:13px;line-height:1.5;">{subtitle}</p>'
        if subtitle else ""
    )
    st.markdown(f"""
<div style="border-bottom:1.5px solid #cde5f2;padding-bottom:16px;margin-bottom:24px;">
  <h1 style="margin:0;font-size:1.4rem;color:#263F59;font-weight:700;letter-spacing:-0.02em;">{title}</h1>
  {sub_html}
</div>
""", unsafe_allow_html=True)


def section_label(text: str) -> None:
    """Uppercase section divider in slate-muted."""
    st.markdown(f"""<div style="
        font-size:10.5px;text-transform:uppercase;letter-spacing:0.1em;
        font-weight:700;color:#b0c8d6;margin:22px 0 10px;
        display:flex;align-items:center;gap:10px;
    ">{text}<span style="flex:1;height:1px;background:#cde5f2;display:block;"></span></div>""",
    unsafe_allow_html=True)


def card(content_html: str, padding: str = "18px 20px") -> None:
    """Sky-mist card with border."""
    st.markdown(f"""
<div style="background:#EAF5FC;border:1.5px solid #cde5f2;border-radius:10px;padding:{padding};">
  {content_html}
</div>
""", unsafe_allow_html=True)


def info_box(text: str, accent: str = "#72BCE8") -> None:
    """Informational callout in sky-mist with accent border."""
    st.markdown(f"""
<div style="background:#EAF5FC;border:1px solid #cde5f2;border-left:3px solid {accent};
     border-radius:0 8px 8px 0;padding:11px 16px;color:#546e82;font-size:13px;line-height:1.65;
     margin-bottom:12px;">
  {text}
</div>
""", unsafe_allow_html=True)


def inline_error(msg: str) -> None:
    """Inline error box."""
    st.markdown(f"""
<div style="background:#fce8e8;border:1px solid #f4c6c6;border-left:3px solid #c94040;
     border-radius:0 8px 8px 0;padding:10px 14px;color:#a03030;font-size:13px;">
  {msg}
</div>
""", unsafe_allow_html=True)


def empty_state(message: str, cta: str = "") -> None:
    """Friendly empty-state box."""
    cta_html = f'<div style="margin-top:8px;font-size:12.5px;color:#7a97a8;">{cta}</div>' if cta else ""
    st.markdown(f"""
<div style="background:#EAF5FC;border:1.5px dashed #b2d5e8;border-radius:10px;
     padding:36px 24px;text-align:center;">
  <div style="color:#7a97a8;font-size:14px;line-height:1.7;">{message}</div>
  {cta_html}
</div>
""", unsafe_allow_html=True)
