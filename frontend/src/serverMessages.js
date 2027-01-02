// Arabic translations for messages that come from the server (Django / DRF),
// which always replies in English. Used by notify() when the UI is Arabic.
// Exact messages first, then patterns for messages that contain values.

const EXACT = {
  // Returns
  "The original sales invoice must be applied first.": "يجب اعتماد فاتورة المبيعات الأصلية أولًا.",
  "The original purchase invoice must be applied first.": "يجب اعتماد فاتورة المشتريات الأصلية أولًا.",
  "The original invoice cannot be changed.": "لا يمكن تغيير الفاتورة الأصلية.",
  "At least one return item is required.": "يجب إضافة مادة واحدة على الأقل للمرتجع.",
  "Cannot confirm an empty sales return.": "لا يمكن تأكيد مرتجع مبيعات فارغ.",
  "Cannot confirm an empty purchase return.": "لا يمكن تأكيد مرتجع مشتريات فارغ.",
  "Confirmed sales return not found.": "لم يتم العثور على مرتجع المبيعات المؤكد.",
  "Confirmed purchase return not found.": "لم يتم العثور على مرتجع المشتريات المؤكد.",
  "Invalid cumulative return totals.": "إجماليات المرتجعات غير صحيحة.",
  "Invalid return quantity.": "كمية المرتجع غير صحيحة.",
  "Invalid return type.": "نوع المرتجع غير صحيح.",
  "Unsupported return type.": "نوع المرتجع غير مدعوم.",
  "No cash refund exists for this sales return.": "لا يوجد استرداد نقدي لمرتجع المبيعات هذا.",
  "No cash refund exists for this purchase return.": "لا يوجد استرداد نقدي لمرتجع المشتريات هذا.",
  "Only draft sales returns can be confirmed.": "يمكن تأكيد مسودات مرتجعات المبيعات فقط.",
  "Only draft purchase returns can be confirmed.": "يمكن تأكيد مسودات مرتجعات المشتريات فقط.",
  "Only draft returns can be deleted.": "يمكن حذف المرتجعات التي ما زالت مسودة فقط.",
  "Only draft returns can be modified.": "يمكن تعديل المرتجعات التي ما زالت مسودة فقط.",
  "Return quantity must be a whole number.": "يجب أن تكون كمية المرتجع عددًا صحيحًا.",
  "Return quantity must be greater than zero.": "يجب أن تكون كمية المرتجع أكبر من صفر.",
  "Sales returns require a sales invoice.": "مرتجع المبيعات يتطلب فاتورة مبيعات.",
  "Sales returns require a sales invoice item.": "مرتجع المبيعات يتطلب مادة من فاتورة المبيعات.",
  "Purchase returns require a purchase invoice.": "مرتجع المشتريات يتطلب فاتورة مشتريات.",
  "Purchase returns require a purchase invoice item.": "مرتجع المشتريات يتطلب مادة من فاتورة المشتريات.",
  "Total returns cannot exceed the invoice total.": "لا يمكن أن يتجاوز إجمالي المرتجعات إجمالي الفاتورة.",
  "This item does not belong to the selected invoice.": "هذه المادة لا تتبع الفاتورة المختارة.",
  "An item does not belong to this invoice.": "إحدى المواد لا تتبع هذه الفاتورة.",
  "Cash box is required for this refund.": "يجب اختيار الصندوق لهذا الاسترداد.",

  // Invoices & payments
  "An invoice is required.": "يجب اختيار فاتورة.",
  "Invoice is not applied.": "الفاتورة غير معتمدة.",
  "This invoice is not applied.": "هذه الفاتورة غير معتمدة.",
  "This invoice is not a cash sale.": "هذه الفاتورة ليست بيعًا نقديًا.",
  "Invoice is already fully paid.": "الفاتورة مدفوعة بالكامل مسبقًا.",
  "Invoice does not belong to your organization.": "الفاتورة لا تتبع شركتك.",
  "Manual payments are only allowed for credit invoices.": "الدفعات اليدوية مسموحة لفواتير الآجل فقط.",
  "Payment amount cannot exceed two decimal places.": "لا يمكن أن يحتوي مبلغ الدفعة على أكثر من خانتين عشريتين.",
  "Payment amount must be greater than zero.": "يجب أن يكون مبلغ الدفعة أكبر من صفر.",
  "Discount must be greater than zero.": "يجب أن يكون الخصم أكبر من صفر.",
  "Discount percent must be less than 100.": "يجب أن تكون نسبة الخصم أقل من 100.",
  "Discount must be less than the invoice total.": "يجب أن يكون الخصم أقل من إجمالي الفاتورة.",
  "Arabic item name is required.": "اسم المادة بالعربي مطلوب.",
  "Amount must be greater than zero.": "يجب أن يكون المبلغ أكبر من صفر.",
  "Due date is required for credit invoices.": "تاريخ الاستحقاق مطلوب لفواتير الآجل.",
  "Cash box is required for cash invoices.": "يجب اختيار الصندوق للفواتير النقدية.",
  "Purchase invoices cannot be deleted after creation.": "لا يمكن حذف فاتورة المشتريات بعد إنشائها.",
  "Purchase invoices cannot be updated after creation.": "لا يمكن تعديل فاتورة المشتريات بعد إنشائها.",
  "Purchase invoice created successfully": "تم إنشاء فاتورة المشتريات بنجاح",
  "You cannot access this receipt.": "لا تملك صلاحية عرض هذا الإيصال.",

  // Quantities & prices
  "Quantity must be a whole number.": "يجب أن تكون الكمية عددًا صحيحًا.",
  "Quantity must be greater than zero.": "يجب أن تكون الكمية أكبر من صفر.",
  "Sales quantity must be a whole number.": "يجب أن تكون كمية البيع عددًا صحيحًا.",
  "Sales quantity must be greater than zero.": "يجب أن تكون كمية البيع أكبر من صفر.",
  "Purchase quantity must be a whole number.": "يجب أن تكون كمية الشراء عددًا صحيحًا.",
  "Purchase quantity must be greater than zero.": "يجب أن تكون كمية الشراء أكبر من صفر.",
  "Damage quantity must be greater than zero.": "يجب أن تكون كمية التالف أكبر من صفر.",
  "USD unit price cannot be negative.": "لا يمكن أن يكون سعر الوحدة بالدولار سالبًا.",
  "USD unit cost cannot be negative.": "لا يمكن أن تكون تكلفة الوحدة بالدولار سالبة.",
  "SYP unit price cannot be negative.": "لا يمكن أن يكون سعر الوحدة بالليرة سالبًا.",
  "Retail price cannot be negative.": "لا يمكن أن يكون سعر المفرق سالبًا.",
  "Wholesale price cannot be negative.": "لا يمكن أن يكون سعر الجملة سالبًا.",
  "Retail tax rate must be between 0 and 100.": "يجب أن تكون نسبة ضريبة المفرق بين 0 و100.",
  "Wholesale tax rate must be between 0 and 100.": "يجب أن تكون نسبة ضريبة الجملة بين 0 و100.",
  "Invalid decimal value or number is too large.": "قيمة عشرية غير صحيحة أو الرقم كبير جدًا.",

  // Exchange rates
  "Exchange rate does not exist.": "سعر الصرف غير موجود.",
  "Exchange rate is required.": "سعر الصرف مطلوب.",
  "Exchange rate must be greater than zero.": "يجب أن يكون سعر الصرف أكبر من صفر.",
  "Exchange rate does not belong to your organization.": "سعر الصرف لا يتبع شركتك.",

  // Cash boxes
  "Cash box is required.": "يجب اختيار الصندوق.",
  "Invalid cash box ID.": "الصندوق غير صحيح.",
  "Invalid cash box for the selected branch.": "الصندوق لا يتبع الفرع المختار.",
  "Invalid cash box for this invoice branch.": "الصندوق لا يتبع فرع هذه الفاتورة.",
  "Invalid cash box for this invoice.": "الصندوق غير صحيح لهذه الفاتورة.",
  "Cash box must belong to the invoice branch.": "يجب أن يتبع الصندوق فرع الفاتورة.",
  "Cash box must belong to the selected branch.": "يجب أن يتبع الصندوق الفرع المختار.",
  "Cash box does not belong to your organization.": "الصندوق لا يتبع شركتك.",
  "Selected cash box must be a cash box.": "الحساب المختار يجب أن يكون صندوقًا نقديًا.",

  // Stock, items, warehouses
  "At least one item is required.": "يجب إضافة مادة واحدة على الأقل.",
  "The same item cannot be added more than once.": "لا يمكن إضافة المادة نفسها أكثر من مرة.",
  "Service items cannot be transferred.": "لا يمكن نقل مواد الخدمات.",
  "Services cannot be damaged.": "لا يمكن تسجيل تالف لمواد الخدمات.",
  "Source warehouse and destination warehouse cannot be the same.": "لا يمكن أن يكون المستودع المصدر هو نفسه المستودع الهدف.",
  "Only draft transfers can be deleted.": "يمكن حذف عمليات النقل التي ما زالت مسودة فقط.",
  "Only draft transfers can be edited.": "يمكن تعديل عمليات النقل التي ما زالت مسودة فقط.",
  "Only draft transfers can be executed.": "يمكن تنفيذ عمليات النقل التي ما زالت مسودة فقط.",
  "Item not found.": "المادة غير موجودة.",
  "Barcode is required.": "الباركود مطلوب.",
  "Warehouse not found.": "المستودع غير موجود.",
  "Warehouse has related records and cannot be deleted.": "لا يمكن حذف المستودع لوجود سجلات مرتبطة به.",
  "Warehouse name already exists in this organization.": "اسم المستودع موجود مسبقًا.",
  "Warehouse does not belong to your organization.": "المستودع لا يتبع شركتك.",
  "Warehouse does not belong to the selected branch.": "المستودع لا يتبع الفرع المختار.",
  "Warehouse must belong to the selected branch.": "يجب أن يتبع المستودع الفرع المختار.",
  "Warehouse and branch must belong to the same organization.": "يجب أن يتبع المستودع والفرع الشركة نفسها.",
  "Branch warehouse must have a branch.": "مستودع الفرع يجب أن يكون له فرع.",
  "Main warehouse should not have a branch.": "المستودع الرئيسي يجب ألا يتبع فرعًا.",
  "warehouse and item are required": "المستودع والمادة مطلوبان.",
  "Damage created successfully": "تم تسجيل التالف بنجاح",

  // Organization & permissions
  "Branch belongs to another organization.": "الفرع يتبع شركة أخرى.",
  "Branch does not belong to your organization.": "الفرع لا يتبع شركتك.",
  "Customer does not belong to your organization.": "الزبون لا يتبع شركتك.",
  "Sales representative does not belong to your organization.": "المندوب لا يتبع شركتك.",
  "No active organization.": "لا توجد شركة فعّالة لهذا الحساب.",
  "You do not have an active organization.": "لا توجد شركة فعّالة لحسابك.",
  "User does not belong to an active organization.": "المستخدم لا يتبع شركة فعّالة.",
  "Only company admins can create branches.": "إنشاء الفروع متاح لمدير الشركة فقط.",
  "Only company admins can manage branches.": "إدارة الفروع متاحة لمدير الشركة فقط.",
  "Only company admins can create items.": "إضافة المواد متاحة لمدير الشركة فقط.",
  "Only company admins can manage items.": "إدارة المواد متاحة لمدير الشركة فقط.",
  "Only company admins can generate barcodes.": "توليد الباركود متاح لمدير الشركة فقط.",
  "Only company admins can manage warehouses.": "إدارة المستودعات متاحة لمدير الشركة فقط.",
  "Only an active company admin can create employees.": "إضافة الموظفين متاحة لمدير الشركة فقط.",
  "Only an active company admin can manage permissions.": "إدارة الصلاحيات متاحة لمدير الشركة فقط.",
  "Only an active company admin can view employees.": "عرض الموظفين متاح لمدير الشركة فقط.",
  "System admin cannot access company items.": "مدير النظام لا يمكنه الوصول إلى مواد الشركة.",
  "System admin cannot access company warehouses.": "مدير النظام لا يمكنه الوصول إلى مستودعات الشركة.",
  "System admin cannot modify branches.": "مدير النظام لا يمكنه تعديل الفروع.",
  "System admin cannot modify items.": "مدير النظام لا يمكنه تعديل المواد.",
  "System admin cannot modify warehouses.": "مدير النظام لا يمكنه تعديل المستودعات.",
  "System admin must specify an organization through a dedicated administration workflow.": "يجب على مدير النظام تحديد الشركة من صفحة الإدارة المخصصة.",

  // Expenses
  "Expense currency cannot be changed.": "لا يمكن تغيير عملة المصروف.",
  "Expenses must be in USD only.": "يجب أن تكون المصاريف بالدولار فقط.",

  // Accounts & profile
  "Authentication required.": "يجب تسجيل الدخول.",
  "Authenticated user is required.": "يجب تسجيل الدخول.",
  "This account has been deactivated.": "تم إيقاف هذا الحساب.",
  "This username already exists.": "اسم المستخدم موجود مسبقًا.",
  "You cannot deactivate your own account.": "لا يمكنك إيقاف حسابك الشخصي.",
  "User has no email.": "لا يوجد بريد إلكتروني لهذا المستخدم.",
  "Verification code sent.": "تم إرسال رمز التحقق.",
  "Profile updated successfully.": "تم تحديث الملف الشخصي بنجاح.",
  "Image must be smaller than 5 MB.": "يجب أن يكون حجم الصورة أقل من 5 ميغابايت.",
  "Only JPG, PNG and WEBP images are allowed.": "يُسمح بصور JPG وPNG وWEBP فقط.",
  "Google credential is required.": "بيانات Google مطلوبة.",
  "Google email is not verified.": "بريد Google غير مؤكد.",
  "Google login failed.": "فشل تسجيل الدخول عبر Google.",
  "Google login is temporarily disabled.": "تسجيل الدخول عبر Google متوقف مؤقتاً.",
  "Invalid Google credential.": "بيانات Google غير صحيحة.",

  // Reports
  "Invalid date range": "نطاق التاريخ غير صحيح.",
  "Invalid date_from": "تاريخ البداية غير صحيح.",
  "Invalid date_to": "تاريخ النهاية غير صحيح.",
  "date_from must not be after date_to": "يجب ألا يكون تاريخ البداية بعد تاريخ النهاية.",

  // Django REST Framework / auth defaults
  "This field is required.": "هذا الحقل مطلوب.",
  "This field may not be blank.": "هذا الحقل لا يمكن أن يكون فارغًا.",
  "This field may not be null.": "هذا الحقل لا يمكن أن يكون فارغًا.",
  "This list may not be empty.": "يجب إضافة عنصر واحد على الأقل.",
  "A valid number is required.": "يجب إدخال رقم صحيح.",
  "A valid integer is required.": "يجب إدخال عدد صحيح.",
  "Not found.": "غير موجود.",
  "Authentication credentials were not provided.": "يجب تسجيل الدخول.",
  "You do not have permission to perform this action.": "لا تملك صلاحية تنفيذ هذا الإجراء.",
  "No active account found with the given credentials": "اسم المستخدم أو كلمة المرور غير صحيحة.",
  "Given token not valid for any token type": "انتهت الجلسة، يرجى تسجيل الدخول من جديد.",
  "Token is invalid or expired": "انتهت الجلسة، يرجى تسجيل الدخول من جديد.",
  "A user with that username already exists.": "اسم المستخدم موجود مسبقًا.",

  // Deleting master data that has related records (2026-12-21)
  "Customer has related records and cannot be deleted.": "لا يمكن حذف الزبون لوجود سجلات مرتبطة به.",
  "Supplier has related records and cannot be deleted.": "لا يمكن حذف المورد لوجود سجلات مرتبطة به.",
  "Branch has related records and cannot be deleted.": "لا يمكن حذف الفرع لوجود سجلات مرتبطة به.",
  "Cash box has related records and cannot be deleted.": "لا يمكن حذف الصندوق لوجود سجلات مرتبطة به.",
  "Expense category has related records and cannot be deleted.": "لا يمكن حذف تصنيف المصاريف لوجود سجلات مرتبطة به.",

  // Prices and damages (2026-12-21)
  "USD unit cost must be greater than zero.": "يجب أن تكون تكلفة الوحدة بالدولار أكبر من صفر.",
  "Damage quantity must be a whole number.": "يجب أن تكون كمية التالف عددًا صحيحًا.",

  // Users and passwords (2026-12-21)
  "You cannot modify a system administrator account.": "لا يمكنك تعديل حساب مدير النظام.",
  "Change your own password from your profile page.": "غيّر كلمة مرورك من صفحة الملف الشخصي.",
  "This account signs in with Google and has no password.": "هذا الحساب يسجّل الدخول عبر Google وليس له كلمة مرور.",
  "Password updated successfully.": "تم تعيين كلمة المرور الجديدة.",
  "Password changed successfully.": "تم تغيير كلمة المرور.",
  "Password is required.": "كلمة المرور مطلوبة.",
  "Current password is incorrect.": "كلمة المرور الحالية غير صحيحة.",
  "The new password must be different from the current password.": "يجب أن تختلف كلمة المرور الجديدة عن الحالية.",
  "This password is too common.": "كلمة المرور هذه شائعة جدًا.",
  "This password is entirely numeric.": "كلمة المرور لا يجوز أن تكون أرقامًا فقط.",
};

// [pattern, (match) => Arabic]
const PATTERNS = [
  [/^Insufficient stock for item '(.+)'\. Available quantity is (.+)\.$/,
    (m) => `الكمية غير كافية للمادة "${m[1]}". الكمية المتوفرة: ${m[2]}.`],
  [/^Not enough stock for (.+)\. Available: (.+)$/,
    (m) => `الكمية غير كافية للمادة "${m[1]}". الكمية المتوفرة: ${m[2]}.`],
  [/^Cannot return (.+) units of invoice item (.+)\. Only (.+) units are available\.$/,
    (m) => `لا يمكن إرجاع ${m[1]} وحدة من مادة الفاتورة رقم ${m[2]}. المتاح للإرجاع ${m[3]} فقط.`],
  [/^Cannot return (.+) units\. Only (.+) units are available\.$/,
    (m) => `لا يمكن إرجاع ${m[1]} وحدة. المتاح للإرجاع ${m[2]} فقط.`],
  [/^Payment cannot exceed remaining amount: (.+)$/,
    (m) => `لا يمكن أن تتجاوز الدفعة المبلغ المتبقي: ${m[1]}`],
  [/^Item (.+) does not belong to your organization\.$/,
    (m) => `المادة ${m[1]} لا تتبع شركتك.`],
  [/^Ensure that there are no more than (\d+) decimal places\.$/,
    (m) => `يجب ألا يزيد عدد الخانات العشرية عن ${m[1]}.`],
  [/^Ensure that there are no more than (\d+) digits in total\.$/,
    (m) => `يجب ألا يزيد عدد الأرقام عن ${m[1]}.`],
  [/^Ensure that there are no more than (\d+) digits before the decimal point\.$/,
    (m) => `يجب ألا يزيد عدد الأرقام قبل الفاصلة العشرية عن ${m[1]}.`],
  [/^Ensure this value is greater than or equal to (.+)\.$/,
    (m) => `يجب أن تكون القيمة أكبر من أو تساوي ${m[1]}.`],
  [/^Ensure this value is less than or equal to (.+)\.$/,
    (m) => `يجب أن تكون القيمة أقل من أو تساوي ${m[1]}.`],
  [/^Ensure this field has no more than (\d+) characters\.$/,
    (m) => `يجب ألا يزيد النص عن ${m[1]} حرفًا.`],
  [/^Invalid pk "(.+)" - object does not exist\.$/,
    () => "العنصر المختار غير موجود."],
  [/^(Datetime|Date) has wrong format\./,
    () => "صيغة التاريخ غير صحيحة."],
  [/^No .+ matches the given query\.$/,
    () => "العنصر المطلوب غير موجود."],
  [/^Unit price must be greater than zero for item '(.+)'\.$/,
    (m) => `يجب أن يكون سعر الوحدة أكبر من صفر للمادة "${m[1]}".`],
  [/^This password is too short\. It must contain at least (\d+) characters?\.$/,
    (m) => `كلمة المرور قصيرة جدًا. يجب أن تتكون من ${m[1]} أحرف على الأقل.`],
  [/^The password is too similar to the (.+)\.$/,
    () => "كلمة المرور قريبة جدًا من بيانات الحساب (مثل اسم المستخدم)."],
];

// Field names DRF puts before messages ("amount: ...")
const FIELD_LABELS = {
  amount: "المبلغ",
  quantity: "الكمية",
  discount_value: "قيمة الخصم",
  discount_type: "نوع الخصم",
  name_en: "الاسم بالإنجليزي",
  items: "المواد",
  item: "المادة",
  name: "الاسم",
  code: "الرمز",
  barcode: "الباركود",
  branch: "الفرع",
  warehouse: "المستودع",
  from_warehouse: "المستودع المصدر",
  to_warehouse: "المستودع الهدف",
  cash_box: "الصندوق",
  customer: "الزبون",
  supplier: "المورد",
  invoice: "الفاتورة",
  exchange_rate: "سعر الصرف",
  due_date: "تاريخ الاستحقاق",
  transfer_date: "تاريخ النقل",
  unit_price_usd: "سعر الوحدة بالدولار",
  unit_cost_usd: "تكلفة الوحدة بالدولار",
  username: "اسم المستخدم",
  password: "كلمة المرور",
  current_password: "كلمة المرور الحالية",
  new_password: "كلمة المرور الجديدة",
  email: "البريد الإلكتروني",
  phone: "الهاتف",
  notes: "الملاحظات",
};

export function translateServerMessage(message) {
  if (typeof message !== "string" || !message) return message;

  const text = message.trim();

  if (EXACT[text]) return EXACT[text];

  for (const [pattern, build] of PATTERNS) {
    const match = text.match(pattern);
    if (match) return build(match);
  }

  // "field: message" lines produced from DRF field errors
  const fieldMatch = text.match(/^([a-z_]+):\s*(.+)$/s);
  if (fieldMatch) {
    const translated = translateServerMessage(fieldMatch[2]);
    const label = FIELD_LABELS[fieldMatch[1]];
    if (translated !== fieldMatch[2] || label) {
      return label ? `${label}: ${translated}` : translated;
    }
  }

  return message;
}

// Translate every line of a (possibly multi-line) message.
export function translateServerText(text) {
  if (typeof text !== "string") return text;
  return text
    .split("\n")
    .map((line) => translateServerMessage(line))
    .join("\n");
}
