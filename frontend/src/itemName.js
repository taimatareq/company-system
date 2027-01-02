// Item names in both languages (owner decision 2026-12-29).
// The API sends display_name ("Arabic - English", or the Arabic name alone);
// this fallback follows the same rule (items/models.py item_display_name).
export function itemLabel(item) {
  if (!item) return "";
  if (item.display_name) return item.display_name;
  const name = (item.name || "").trim();
  const nameEn = (item.name_en || "").trim();
  return nameEn && nameEn !== name ? `${name} - ${nameEn}` : name;
}

export default itemLabel;
