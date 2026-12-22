import { translateServerMessage, translateServerText } from "./serverMessages";
import { formatApiError } from "./notify";

describe("translateServerMessage", () => {
  test("translates the original-invoice message reported from returns", () => {
    expect(
      translateServerMessage("The original sales invoice must be applied first.")
    ).toBe("يجب اعتماد فاتورة المبيعات الأصلية أولًا.");
  });

  test("keeps item names and numbers in messages with values", () => {
    expect(
      translateServerMessage("Insufficient stock for item 'زيت محرك 20w-50'. Available quantity is 3.00.")
    ).toBe('الكمية غير كافية للمادة "زيت محرك 20w-50". الكمية المتوفرة: 3.00.');

    expect(
      translateServerMessage("Cannot return 5 units. Only 2 units are available.")
    ).toBe("لا يمكن إرجاع 5 وحدة. المتاح للإرجاع 2 فقط.");

    expect(
      translateServerMessage("Payment cannot exceed remaining amount: 92.41")
    ).toBe("لا يمكن أن تتجاوز الدفعة المبلغ المتبقي: 92.41");
  });

  test("translates DRF field errors with Arabic field labels", () => {
    expect(translateServerMessage("amount: This field is required.")).toBe(
      "المبلغ: هذا الحقل مطلوب."
    );
    expect(
      translateServerMessage("unknown_field: Ensure that there are no more than 2 decimal places.")
    ).toBe("يجب ألا يزيد عدد الخانات العشرية عن 2.");
  });

  test("leaves unknown messages unchanged", () => {
    expect(translateServerMessage("Something new from the server.")).toBe(
      "Something new from the server."
    );
  });

  test("the raw array from the returns page becomes one Arabic line", () => {
    const body = ["The original sales invoice must be applied first."];
    expect(translateServerText(formatApiError(body))).toBe(
      "يجب اعتماد فاتورة المبيعات الأصلية أولًا."
    );
  });
});

describe("messages added 2026-12-21", () => {
  test("delete protection, zero price and password messages are Arabic", () => {
    expect(
      translateServerMessage("Customer has related records and cannot be deleted.")
    ).toBe("لا يمكن حذف الزبون لوجود سجلات مرتبطة به.");
    expect(
      translateServerMessage("Unit price must be greater than zero for item 'P1'.")
    ).toBe('يجب أن يكون سعر الوحدة أكبر من صفر للمادة "P1".');
    expect(
      translateServerMessage("This password is too short. It must contain at least 8 characters.")
    ).toBe("كلمة المرور قصيرة جدًا. يجب أن تتكون من 8 أحرف على الأقل.");
    expect(
      translateServerText(formatApiError({ current_password: ["Current password is incorrect."] }))
    ).toBe("كلمة المرور الحالية: كلمة المرور الحالية غير صحيحة.");
  });
});
