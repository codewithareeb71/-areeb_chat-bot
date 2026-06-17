import re
import html
from typing import List, Optional
from PyQt6.QtWidgets import QTextBrowser, QWidget, QVBoxLayout
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QTextCursor, QFont, QDesktopServices
from ui.theme_manager import ThemeManager
from ui.components.code_block import CodeBlockWidget


class MarkdownRenderer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.theme = ThemeManager.get_instance()
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._content = ""

    def set_content(self, markdown_text: str):
        self._content = markdown_text
        self._clear()
        self._render(markdown_text)

    def _clear(self):
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _render(self, text: str):
        blocks = self._split_blocks(text)
        for block in blocks:
            widget = self._render_block(block)
            if widget:
                self._layout.addWidget(widget)
        self._layout.addStretch()

    def _split_blocks(self, text: str) -> List[str]:
        pattern = r"(```[\w]*\n[\s\S]*?```)"
        parts = re.split(pattern, text)
        return [p for p in parts if p.strip()]

    def _render_block(self, block: str) -> Optional[QWidget]:
        code_match = re.match(r"```(\w*)\n([\s\S]*?)```", block)
        if code_match:
            language = code_match.group(1) or "text"
            code = code_match.group(2)
            return CodeBlockWidget(code, language)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        browser.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        browser.setStyleSheet(
            "QTextBrowser { background: transparent; border: none; padding: 0; }"
        )
        html_content = self._markdown_to_html(block)
        browser.setHtml(html_content)
        browser.document().setDocumentMargin(0)

        browser.anchorClicked.connect(self._handle_link)

        doc_height = int(browser.document().size().height()) + 5
        browser.setMaximumHeight(doc_height)
        browser.setMinimumHeight(20)

        font = QFont("Segoe UI", 14)
        browser.setFont(font)

        return browser

    def _handle_link(self, url: QUrl):
        QDesktopServices.openUrl(url)

    def _markdown_to_html(self, md: str) -> str:
        colors = self.theme.get_colors()
        text_color = colors["text_primary"]
        link_color = colors["accent"]

        lines = md.split("\n")
        html_parts = []
        in_list = False
        in_table = False

        for i, line in enumerate(lines):
            stripped = line.strip()

            if not stripped:
                if in_list:
                    html_parts.append("</ul>")
                    in_list = False
                if in_table:
                    html_parts.append("</table>")
                    in_table = False
                html_parts.append("<br>")
                continue

            # Headers
            header_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            if header_match:
                level = len(header_match.group(1))
                text = self._inline_markdown(header_match.group(2))
                sizes = {1: "28px", 2: "24px", 3: "20px", 4: "18px", 5: "16px", 6: "14px"}
                html_parts.append(
                    f"<h{level} style='font-size: {sizes[level]}; font-weight: 700; "
                    f"margin: 12px 0 6px 0; color: {text_color};'>{text}</h{level}>"
                )
                continue

            # Code block (inline)
            if stripped.startswith("```"):
                continue

            # Table
            if "|" in stripped and "---" in stripped:
                if not in_table:
                    html_parts.append("<table style='border-collapse: collapse; width: 100%; margin: 8px 0;'>")
                    in_table = True
                continue

            if in_table and stripped.startswith("|"):
                cols = [c.strip() for c in stripped.split("|") if c.strip()]
                if html_parts and "thead" not in html_parts[-1] if html_parts else False:
                    pass

                row_html = "<tr>"
                for col in cols:
                    row_html += f"<td style='border: 1px solid {colors['border']}; padding: 6px 12px;'>{self._inline_markdown(col)}</td>"
                row_html += "</tr>"
                html_parts.append(row_html)
                continue

            if in_table:
                html_parts.append("</table>")
                in_table = False

            # Unordered list
            list_match = re.match(r"^[\s]*[-*+]\s+(.+)$", stripped)
            if list_match:
                if not in_list:
                    html_parts.append("<ul style='margin: 4px 0; padding-left: 24px;'>")
                    in_list = True
                html_parts.append(f"<li style='margin: 2px 0;'>{self._inline_markdown(list_match.group(1))}</li>")
                continue

            if in_list:
                html_parts.append("</ul>")
                in_list = False

            # Ordered list
            olist_match = re.match(r"^[\s]*(\d+)\.\s+(.+)$", stripped)
            if olist_match:
                if not in_list:
                    html_parts.append("<ol style='margin: 4px 0; padding-left: 24px;'>")
                    in_list = True
                html_parts.append(f"<li style='margin: 2px 0;'>{self._inline_markdown(olist_match.group(2))}</li>")
                continue

            if in_list:
                html_parts.append("</ul>")
                in_list = False

            # Horizontal rule
            if re.match(r"^[-*_]{3,}$", stripped):
                html_parts.append(f"<hr style='border: none; border-top: 1px solid {colors['border']}; margin: 16px 0;'>")
                continue

            # Blockquote
            if stripped.startswith(">"):
                quote_text = self._inline_markdown(stripped[1:].strip())
                html_parts.append(
                    f"<blockquote style='border-left: 3px solid {colors['accent']}; "
                    f"margin: 8px 0; padding: 8px 16px; color: {colors['text_secondary']}; "
                    f"background: {colors['bg_tertiary']}; border-radius: 4px;'>{quote_text}</blockquote>"
                )
                continue

            # Regular paragraph
            text = self._inline_markdown(stripped)
            html_parts.append(
                f"<p style='margin: 4px 0; line-height: 1.6; font-size: 14px; color: {text_color};'>{text}</p>"
            )

        if in_list:
            html_parts.append("</ul>")
        if in_table:
            html_parts.append("</table>")

        html_body = "\n".join(html_parts)

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: 'Segoe UI', -apple-system, sans-serif;
                    font-size: 14px;
                    line-height: 1.6;
                    color: {text_color};
                    margin: 0;
                    padding: 0;
                }}
                a {{
                    color: {link_color};
                    text-decoration: none;
                }}
                a:hover {{
                    text-decoration: underline;
                }}
                code {{
                    background: {colors['code_bg']};
                    padding: 2px 6px;
                    border-radius: 4px;
                    font-family: 'Cascadia Code', 'Fira Code', monospace;
                    font-size: 13px;
                }}
                pre {{
                    background: {colors['code_bg']};
                    padding: 12px;
                    border-radius: 8px;
                    overflow-x: auto;
                    font-family: 'Cascadia Code', 'Fira Code', monospace;
                    font-size: 13px;
                }}
                img {{
                    max-width: 100%;
                    border-radius: 8px;
                }}
            </style>
        </head>
        <body>{html_body}</body>
        </html>
        """

    def _inline_markdown(self, text: str) -> str:
        escaped = html.escape(text)

        escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
        escaped = re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)
        escaped = re.sub(r"~~(.+?)~~", r"<del>\1</del>", escaped)
        escaped = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            r'<a href="\2">\1</a>',
            escaped,
        )
        escaped = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', escaped)

        return escaped
