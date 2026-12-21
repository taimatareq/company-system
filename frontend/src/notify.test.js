import { formatApiError } from "./notify";
import { confirmDialog, subscribeConfirmDialog } from "./confirmDialog";

describe("formatApiError", () => {
  test("uses detail when present", () => {
    expect(formatApiError({ detail: "Insufficient stock." })).toBe("Insufficient stock.");
  });

  test("joins field errors as readable lines instead of raw JSON", () => {
    expect(
      formatApiError({ name: ["This field is required."], code: ["Already exists."] })
    ).toBe("name: This field is required.\ncode: Already exists.");
  });

  test("shows non_field_errors without the field name", () => {
    expect(formatApiError({ non_field_errors: ["Branch is required."] })).toBe(
      "Branch is required."
    );
  });

  test("handles plain strings, arrays and errors", () => {
    expect(formatApiError("Failed")).toBe("Failed");
    expect(formatApiError(["A", "B"])).toBe("A\nB");
    expect(formatApiError(new Error("Network down"))).toBe("Network down");
  });

  test("falls back when there is nothing to show", () => {
    expect(formatApiError(null, "Save failed")).toBe("Save failed");
    expect(formatApiError({}, "Save failed")).toBe("Save failed");
  });
});

describe("confirmDialog", () => {
  test("resolves with the answer given by the host", async () => {
    const unsubscribe = subscribeConfirmDialog((request) => {
      expect(request.message).toBe("Delete this draft?");
      request.resolve(true);
    });

    await expect(confirmDialog({ message: "Delete this draft?" })).resolves.toBe(true);

    unsubscribe();
  });

  test("accepts a plain message string", async () => {
    const unsubscribe = subscribeConfirmDialog((request) => request.resolve(false));

    await expect(confirmDialog("Execute transfer?")).resolves.toBe(false);

    unsubscribe();
  });
});
