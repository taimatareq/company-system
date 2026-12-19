// Gives printed receipts the same fonts as the app (Inter for Latin text and
// numbers, Tajawal for Arabic). Receipts are opened in a blank window, which
// does not see the app's stylesheets, so the self-hosted font files are
// declared again inside the receipt document. No internet connection needed.
import inter400 from "@fontsource/inter/files/inter-latin-400-normal.woff2";
import inter700 from "@fontsource/inter/files/inter-latin-700-normal.woff2";
import tajawal400 from "@fontsource/tajawal/files/tajawal-arabic-400-normal.woff2";
import tajawal700 from "@fontsource/tajawal/files/tajawal-arabic-700-normal.woff2";

export const RECEIPT_FONT_STACK =
  '"Inter", "Tajawal", Tahoma, Arial, sans-serif';

const absolute = (url) => new URL(url, window.location.origin).href;

const fontFace = (family, url, weight) => `
@font-face {
  font-family: "${family}";
  src: url("${absolute(url)}") format("woff2");
  font-weight: ${weight};
  font-style: normal;
  font-display: swap;
}`;

export const receiptFontStyle = () => `<style data-receipt-fonts>
${fontFace("Inter", inter400, 400)}
${fontFace("Inter", inter700, 700)}
${fontFace("Tajawal", tajawal400, 400)}
${fontFace("Tajawal", tajawal700, 700)}
html, body, body * {
  font-family: ${RECEIPT_FONT_STACK} !important;
}
</style>`;

// Insert the font style into a receipt's HTML before writing it to a window.
export const withSystemFonts = (html) => {
  const text = String(html ?? "");
  const style = receiptFontStyle();

  if (/<\/head>/i.test(text)) {
    return text.replace(/<\/head>/i, `${style}</head>`);
  }

  if (/<head[^>]*>/i.test(text)) {
    return text.replace(/<head[^>]*>/i, (head) => `${head}${style}`);
  }

  return `${style}${text}`;
};
