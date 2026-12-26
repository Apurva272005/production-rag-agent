from __future__ import annotations

import html
from pathlib import Path
from typing import Any

import streamlit as st


THEME_TOKENS: dict[str, dict[str, str]] = {
    "light": {
        "mode": "light",
        "canvas": "#F4F7FA",
        "surface": "#FFFFFF",
        "surface_glass": "rgba(255, 255, 255, 0.78)",
        "surface_muted": "#EAF1F5",
        "border": "rgba(15, 41, 64, 0.11)",
        "border_strong": "rgba(11, 122, 136, 0.34)",
        "ink": "#0F2940",
        "muted": "#516A80",
        "accent": "#0B7A88",
        "accent_strong": "#075E69",
        "accent_soft": "#E1F3F5",
        "accent_glow": "rgba(11, 122, 136, 0.16)",
        "accent_2": "#4F46E5",
        "accent_2_glow": "rgba(79, 70, 229, 0.10)",
        "error": "#C93B3B",
        "error_soft": "#FEE2E2",
        "error_ink": "#991B1B",
        "warning": "#C98A1A",
        "warning_soft": "#FEF3C7",
        "warning_ink": "#92400E",
        "success": "#0F8A5F",
        "success_soft": "#D1FAE5",
        "success_ink": "#065F46",
        "info_soft": "#DBEAFE",
        "info_ink": "#1E40AF",
        "shadow_sm": "0 2px 8px rgba(15, 41, 64, 0.05), 0 1px 2px rgba(15, 41, 64, 0.04)",
        "shadow": "0 12px 32px rgba(15, 41, 64, 0.08), 0 2px 6px rgba(15, 41, 64, 0.04)",
        "shadow_lg": "0 24px 48px rgba(15, 41, 64, 0.12), 0 4px 12px rgba(15, 41, 64, 0.06)",
        "highlight": "inset 0 1px 0 rgba(255, 255, 255, 0.65)",
    },
    "dark": {
        "mode": "dark",
        "canvas": "#0B1220",
        "surface": "#131E33",
        "surface_glass": "rgba(19, 30, 51, 0.72)",
        "surface_muted": "#1A2740",
        "border": "rgba(148, 173, 199, 0.16)",
        "border_strong": "rgba(56, 208, 224, 0.42)",
        "ink": "#ECF3FA",
        "muted": "#94ADC7",
        "accent": "#22B8C9",
        "accent_strong": "#38D0E0",
        "accent_soft": "rgba(34, 184, 201, 0.16)",
        "accent_glow": "rgba(34, 184, 201, 0.22)",
        "accent_2": "#818CF8",
        "accent_2_glow": "rgba(129, 140, 248, 0.16)",
        "error": "#F87171",
        "error_soft": "rgba(248, 113, 113, 0.18)",
        "error_ink": "#FCA5A5",
        "warning": "#FBBF24",
        "warning_soft": "rgba(251, 191, 36, 0.18)",
        "warning_ink": "#FDE68A",
        "success": "#34D399",
        "success_soft": "rgba(52, 211, 153, 0.18)",
        "success_ink": "#6EE7B7",
        "info_soft": "rgba(96, 165, 250, 0.18)",
        "info_ink": "#93C5FD",
        "shadow_sm": "0 2px 8px rgba(0, 0, 0, 0.28), 0 1px 2px rgba(0, 0, 0, 0.20)",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.40), 0 2px 8px rgba(0, 0, 0, 0.24)",
        "shadow_lg": "0 24px 56px rgba(0, 0, 0, 0.52), 0 6px 16px rgba(0, 0, 0, 0.30)",
        "highlight": "inset 0 1px 0 rgba(255, 255, 255, 0.08)",
    },
}

# Crisp Lucide-style inline SVG icon paths (24x24 viewBox, stroke=currentColor)
LUCIDE_PATHS: dict[str, str] = {
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "file_text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "message": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "folder": '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
    "sparkles": '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "alert": '<circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/>',
    "check_circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/>',
    "server": '<rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/>',
}


def svg_icon(name: str, size: int = 16, stroke_width: float = 1.9, extra_class: str = "") -> str:
    """Return an inline Lucide-style SVG icon string."""
    body = LUCIDE_PATHS.get(name, LUCIDE_PATHS["sparkles"])
    cls = f"portal-icon {extra_class}".strip()
    return (
        f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def brand_mark(size: int = 34) -> str:
    """Return a clean geometric layered-knowledge inline SVG brand mark."""
    tokens = get_theme_tokens()
    accent = tokens["accent"]
    accent_2 = tokens["accent_2"]
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<defs><linearGradient id="ragMarkGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{accent}"/>'
        f'<stop offset="100%" stop-color="{accent_2}"/>'
        f'</linearGradient></defs>'
        f'<rect width="40" height="40" rx="11" fill="url(#ragMarkGrad)"/>'
        f'<path d="M20 9L30 14.5L20 20L10 14.5L20 9Z" fill="white" fill-opacity="0.96"/>'
        f'<path d="M10 19.5L20 25L30 19.5" stroke="white" stroke-opacity="0.82" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M10 24.5L20 30L30 24.5" stroke="white" stroke-opacity="0.58" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def get_theme_mode() -> str:
    """Return the active Streamlit native theme ('light' or 'dark')."""
    try:
        theme_type = st.context.theme.type
        if theme_type in {"light", "dark"}:
            return theme_type
    except Exception:
        pass
    return "light"


def get_theme_tokens(mode: str | None = None) -> dict[str, str]:
    """Return design token dictionary for the active theme (used by CSS and 3D iframes)."""
    resolved = mode if mode in THEME_TOKENS else get_theme_mode()
    return dict(THEME_TOKENS[resolved])


def _theme_css_vars(tokens: dict[str, str]) -> str:
    lines = [
        f"--portal-{key.replace('_', '-')}: {value};"
        for key, value in tokens.items()
        if key != "mode"
    ]
    return ":root {\n  " + "\n  ".join(lines) + "\n}"


def inject_styles() -> None:
    css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
    tokens = get_theme_tokens()
    st.markdown(
        f"<style>{css}\n{_theme_css_vars(tokens)}</style>",
        unsafe_allow_html=True,
    )


def inject_tilt_script() -> None:
    """Install a single rerun-safe delegated 3D card-tilt handler on document."""
    st.html(
        """<script>
(() => {
  if (window.__portalTiltInstalled) return;
  window.__portalTiltInstalled = true;

  const prefersReduced = () =>
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isTouch = () =>
    window.matchMedia && window.matchMedia('(hover: none)').matches;

  let activeCard = null;
  let rafId = 0;
  let lastEvent = null;

  const resetCard = (card) => {
    if (!card) return;
    card.style.transform = '';
    card.style.setProperty('--tilt-x', '50%');
    card.style.setProperty('--tilt-y', '50%');
  };

  const applyTilt = () => {
    rafId = 0;
    if (!activeCard || !lastEvent) return;
    const rect = activeCard.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const px = (lastEvent.clientX - rect.left) / rect.width;
    const py = (lastEvent.clientY - rect.top) / rect.height;
    const rx = (0.5 - py) * 7;
    const ry = (px - 0.5) * 7;
    activeCard.style.transform =
      `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translateY(-2px)`;
    activeCard.style.setProperty('--tilt-x', `${(px * 100).toFixed(1)}%`);
    activeCard.style.setProperty('--tilt-y', `${(py * 100).toFixed(1)}%`);
  };

  document.addEventListener('pointermove', (e) => {
    if (prefersReduced() || isTouch()) return;
    const card = e.target && e.target.closest ? e.target.closest('[data-tilt-card]') : null;
    if (card !== activeCard) {
      resetCard(activeCard);
      activeCard = card;
    }
    if (!activeCard) return;
    lastEvent = e;
    if (!rafId) rafId = window.requestAnimationFrame(applyTilt);
  }, { passive: true });

  document.addEventListener('pointerleave', () => {
    resetCard(activeCard);
    activeCard = null;
  }, true);

  document.addEventListener('pointercancel', () => {
    resetCard(activeCard);
    activeCard = null;
  }, true);
})();
</script>""",
        unsafe_allow_javascript=True,
    )


def role_badge(role: str) -> str:
    safe_role = role if role in {"admin", "faculty", "student"} else "student"
    return f'<span class="role-badge role-{safe_role}">{safe_role}</span>'


def initials(email: str | None) -> str:
    value = (email or "U").split("@", 1)[0].replace(".", " ").replace("_", " ")
    parts = [part for part in value.split() if part]
    return "".join(part[0] for part in parts[:2]).upper() or "U"


def page_header(eyebrow: str, title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="portal-eyebrow">{html.escape(eyebrow)}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="portal-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="portal-subtitle">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def alert_card(message: str, tone: str = "error") -> None:
    icon_name = {"error": "alert", "warning": "alert", "success": "check_circle"}.get(tone, "sparkles")
    safe_tone = tone if tone in {"error", "warning", "success"} else "info"
    st.markdown(
        f'<div class="portal-alert {safe_tone}">{svg_icon(icon_name, 16, extra_class="portal-alert-icon")}'
        f'<span>{html.escape(message)}</span></div>',
        unsafe_allow_html=True,
    )


def stat_card(label: str, value: Any, icon: str = "activity") -> None:
    icon_html = svg_icon(icon, 15) if icon in LUCIDE_PATHS else html.escape(icon)
    st.markdown(
        f'<div class="portal-card portal-stat-card" data-tilt-card>'
        f'<div class="stat-label">{icon_html}<span>{html.escape(str(label))}</span></div>'
        f'<div class="stat-value">{html.escape(str(value))}</div></div>',
        unsafe_allow_html=True,
    )


def empty_state(title: str, subtitle: str = "", icon: str = "inbox") -> None:
    """Render an animated empty state with an inline Lucide SVG."""
    subtitle_html = f'<div class="empty-state-subtitle">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="empty-state">'
        f'<div class="empty-state-icon">{svg_icon(icon, 26, stroke_width=1.6)}</div>'
        f'<div class="empty-state-title">{html.escape(title)}</div>'
        f'{subtitle_html}</div>',
        unsafe_allow_html=True,
    )


def skeleton_cards(count: int = 3, height_px: int = 92) -> None:
    """Render shimmer skeleton placeholder cards while loading data."""
    items = "".join(
        f'<div class="portal-skeleton" style="height:{int(height_px)}px"></div>'
        for _ in range(max(1, count))
    )
    st.markdown(f'<div class="portal-skeleton-grid">{items}</div>', unsafe_allow_html=True)
