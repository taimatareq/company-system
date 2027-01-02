import { itemLabel } from "./itemName";

test("item label shows both names, or the Arabic one alone", () => {
  expect(itemLabel({ name: "زيت محرك", name_en: "Engine Oil" })).toBe("زيت محرك - Engine Oil");
  expect(itemLabel({ name: "زيت محرك", name_en: "" })).toBe("زيت محرك");
  expect(itemLabel({ name: "زيت محرك" })).toBe("زيت محرك");
  expect(itemLabel({ name: "AD BLUE", name_en: "AD BLUE" })).toBe("AD BLUE");
  expect(itemLabel({ name: "x", name_en: "y", display_name: "from server" })).toBe("from server");
  expect(itemLabel(null)).toBe("");
});
