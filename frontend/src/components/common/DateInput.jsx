import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useTranslation } from "react-i18next";

/*
 * Themed replacement for <input type="date"> and <input type="datetime-local">.
 * The browser's own calendar cannot be styled (Chrome/Edge), so this draws
 * its own. Values keep the native formats ("YYYY-MM-DD" or
 * "YYYY-MM-DDTHH:mm") and onChange receives { target: { value } }, so pages
 * can swap the element without touching their logic.
 */

const MONTHS = {
  ar: [
    "كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران",
    "تموز", "آب", "أيلول", "تشرين الأول", "تشرين الثاني", "كانون الأول",
  ],
  en: [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ],
};

// Index 0 = Sunday (JavaScript getDay order)
const WEEKDAYS = {
  ar: ["أحد", "اثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة", "سبت"],
  en: ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"],
};

// Arabic calendars here start on Saturday, English on Sunday.
const WEEK_START = { ar: 6, en: 0 };

const pad = (n) => String(n).padStart(2, "0");

export function parseValue(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(value || "");
  if (!match) return null;
  return {
    year: Number(match[1]),
    month: Number(match[2]) - 1,
    day: Number(match[3]),
    hour: match[4] !== undefined ? Number(match[4]) : null,
    minute: match[5] !== undefined ? Number(match[5]) : null,
  };
}

export function buildValue({ year, month, day, hour, minute }, withTime) {
  const date = `${year}-${pad(month + 1)}-${pad(day)}`;
  return withTime ? `${date}T${pad(hour ?? 0)}:${pad(minute ?? 0)}` : date;
}

export function formatDisplay(value, withTime) {
  const parts = parseValue(value);
  if (!parts) return "";
  const date = `${pad(parts.day)}/${pad(parts.month + 1)}/${parts.year}`;
  if (!withTime || parts.hour === null) return date;
  return `${date}  ${pad(parts.hour)}:${pad(parts.minute)}`;
}

export function monthGrid(year, month, weekStart) {
  const first = new Date(year, month, 1);
  const offset = (first.getDay() - weekStart + 7) % 7;
  const cells = [];
  for (let i = 0; i < 42; i += 1) {
    const date = new Date(year, month, 1 - offset + i);
    cells.push({
      year: date.getFullYear(),
      month: date.getMonth(),
      day: date.getDate(),
      outside: date.getMonth() !== month,
    });
  }
  return cells;
}

const sameDay = (a, b) =>
  !!a && !!b && a.year === b.year && a.month === b.month && a.day === b.day;

function nowParts() {
  const now = new Date();
  return {
    year: now.getFullYear(),
    month: now.getMonth(),
    day: now.getDate(),
    hour: now.getHours(),
    minute: now.getMinutes(),
  };
}

function shiftDay(parts, days) {
  const date = new Date(parts.year, parts.month, parts.day + days);
  return {
    ...parts,
    year: date.getFullYear(),
    month: date.getMonth(),
    day: date.getDate(),
  };
}

const POPOVER_WIDTH = 300;

function DateInput({
  type = "date",
  value,
  onChange,
  disabled = false,
  title,
  placeholder,
  className = "",
  id,
  name,
}) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || "en").startsWith("ar") ? "ar" : "en";
  const withTime = type === "datetime-local";

  const popoverId = useId();
  const inputRef = useRef(null);
  const popoverRef = useRef(null);
  const gridRef = useRef(null);

  const [open, setOpen] = useState(false);
  const [view, setView] = useState("days"); // "days" | "months"
  const [visible, setVisible] = useState(() => {
    const parts = parseValue(value) || nowParts();
    return { year: parts.year, month: parts.month };
  });
  const [focused, setFocused] = useState(null);
  const [position, setPosition] = useState(null);

  const selected = parseValue(value);
  const today = nowParts();

  const emit = useCallback(
    (next) => {
      if (onChange) onChange({ target: { value: next, name } });
    },
    [onChange, name]
  );

  const openPicker = () => {
    if (disabled) return;
    const parts = parseValue(value) || nowParts();
    setVisible({ year: parts.year, month: parts.month });
    setFocused(parts);
    setView("days");
    setOpen(true);
  };

  const close = useCallback((refocus = true) => {
    setOpen(false);
    if (refocus && inputRef.current) inputRef.current.focus();
  }, []);

  // Place the popover under (or above) the field, inside the viewport.
  const place = useCallback(() => {
    const input = inputRef.current;
    const popover = popoverRef.current;
    if (!input) return;
    const rect = input.getBoundingClientRect();
    const height = popover ? popover.offsetHeight : 360;
    const rtl = document.documentElement.dir === "rtl" || document.body.dir === "rtl";

    let left = rtl ? rect.right - POPOVER_WIDTH : rect.left;
    left = Math.max(8, Math.min(left, window.innerWidth - POPOVER_WIDTH - 8));

    let top = rect.bottom + 6;
    if (top + height > window.innerHeight - 8 && rect.top - height - 6 > 8) {
      top = rect.top - height - 6;
    }
    setPosition({ top, left });
  }, []);

  useLayoutEffect(() => {
    if (open) place();
  }, [open, view, visible, place]);

  useEffect(() => {
    if (!open) return undefined;

    const onPointerDown = (event) => {
      if (
        popoverRef.current?.contains(event.target) ||
        inputRef.current?.contains(event.target)
      ) {
        return;
      }
      close(false);
    };
    const onKey = (event) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        close();
      }
    };

    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKey, true);
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKey, true);
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [open, close, place]);

  // Keep keyboard focus on the focused day while navigating.
  useEffect(() => {
    if (!open || view !== "days" || !focused || !gridRef.current) return;
    const key = `${focused.year}-${focused.month}-${focused.day}`;
    const button = gridRef.current.querySelector(`[data-day="${key}"]`);
    if (button) button.focus({ preventScroll: true });
  }, [open, view, focused]);

  const pickDay = (cell) => {
    const time = withTime
      ? selected && selected.hour !== null
        ? { hour: selected.hour, minute: selected.minute }
        : { hour: today.hour, minute: today.minute }
      : {};
    emit(buildValue({ ...cell, ...time }, withTime));
    if (!withTime) close();
    else {
      setFocused(cell);
      if (cell.outside) setVisible({ year: cell.year, month: cell.month });
    }
  };

  const setTime = (field, amount) => {
    const base = selected || { ...today };
    emit(buildValue({ ...base, [field]: Number(amount) }, true));
  };

  const moveMonth = (delta) => {
    const date = new Date(visible.year, visible.month + delta, 1);
    setVisible({ year: date.getFullYear(), month: date.getMonth() });
    if (focused) {
      const days = new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate();
      setFocused({
        ...focused,
        year: date.getFullYear(),
        month: date.getMonth(),
        day: Math.min(focused.day, days),
      });
    }
  };

  const onGridKeyDown = (event) => {
    if (!focused) return;
    const rtl = lang === "ar";
    const steps = {
      ArrowLeft: rtl ? 1 : -1,
      ArrowRight: rtl ? -1 : 1,
      ArrowUp: -7,
      ArrowDown: 7,
    };
    if (steps[event.key] !== undefined) {
      event.preventDefault();
      const next = shiftDay(focused, steps[event.key]);
      setFocused(next);
      if (next.month !== visible.month || next.year !== visible.year) {
        setVisible({ year: next.year, month: next.month });
      }
    } else if (event.key === "PageUp" || event.key === "PageDown") {
      event.preventDefault();
      moveMonth(event.key === "PageUp" ? -1 : 1);
    }
  };

  const goToday = () => {
    const now = nowParts();
    emit(buildValue(now, withTime));
    if (!withTime) close();
    else {
      setVisible({ year: now.year, month: now.month });
      setFocused(now);
    }
  };

  const weekStart = WEEK_START[lang];
  const weekdays = Array.from({ length: 7 }, (_, i) => WEEKDAYS[lang][(weekStart + i) % 7]);
  const cells = monthGrid(visible.year, visible.month, weekStart);
  const display = formatDisplay(value, withTime);
  // Isolate the digits so "22/12/2026 14:30" keeps its order in RTL.
  const shown = display ? `\u2066${display}\u2069` : "";

  const prevLabel = view === "days" ? t("datepicker_prev_month") : t("datepicker_prev_year");
  const nextLabel = view === "days" ? t("datepicker_next_month") : t("datepicker_next_year");
  const step = (delta) =>
    view === "days"
      ? moveMonth(delta)
      : setVisible((v) => ({ ...v, year: v.year + delta }));

  return (
    <span
      className={`date-input${withTime ? " date-input--time" : ""}${disabled ? " is-disabled" : ""}`}
    >
      <input
        ref={inputRef}
        id={id}
        name={name}
        type="text"
        readOnly
        className={`date-input-field ${className}`.trim()}
        value={shown}
        placeholder={placeholder || t(withTime ? "datepicker_select_datetime" : "datepicker_select_date")}
        title={title}
        disabled={disabled}
        role="combobox"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={popoverId}
        onClick={() => (open ? close(false) : openPicker())}
        onKeyDown={(event) => {
          if (["Enter", " ", "ArrowDown"].includes(event.key)) {
            event.preventDefault();
            openPicker();
          }
        }}
      />
      <svg
        className="date-input-icon"
        viewBox="0 0 24 24"
        aria-hidden="true"
        onClick={() => !disabled && (open ? close(false) : openPicker())}
      >
        <rect x="3.5" y="5" width="17" height="15" rx="2.5" />
        <path d="M3.5 9.5h17M8 3v4M16 3v4" />
      </svg>

      {open &&
        createPortal(
          <div
            ref={popoverRef}
            id={popoverId}
            className="date-popover"
            role="dialog"
            aria-label={title || t("datepicker_select_date")}
            dir={lang === "ar" ? "rtl" : "ltr"}
            style={{
              top: position ? position.top : -9999,
              left: position ? position.left : -9999,
              width: POPOVER_WIDTH,
            }}
          >
            <div className="date-popover-header">
              <button
                type="button"
                className="date-nav-btn"
                aria-label={prevLabel}
                title={prevLabel}
                onClick={() => step(-1)}
              >
                <span aria-hidden="true">{lang === "ar" ? "›" : "‹"}</span>
              </button>

              <button
                type="button"
                className="date-title-btn"
                onClick={() => setView(view === "days" ? "months" : "days")}
              >
                {view === "days"
                  ? `${MONTHS[lang][visible.month]} ${visible.year}`
                  : visible.year}
              </button>

              <button
                type="button"
                className="date-nav-btn"
                aria-label={nextLabel}
                title={nextLabel}
                onClick={() => step(1)}
              >
                <span aria-hidden="true">{lang === "ar" ? "‹" : "›"}</span>
              </button>
            </div>

            {view === "days" ? (
              <>
                <div className="date-weekdays">
                  {weekdays.map((day) => (
                    <span key={day}>{day}</span>
                  ))}
                </div>

                <div className="date-grid" ref={gridRef} onKeyDown={onGridKeyDown}>
                  {cells.map((cell) => {
                    const key = `${cell.year}-${cell.month}-${cell.day}`;
                    const isSelected = sameDay(cell, selected);
                    const isFocused = sameDay(cell, focused);
                    return (
                      <button
                        type="button"
                        key={key}
                        data-day={key}
                        tabIndex={isFocused ? 0 : -1}
                        className={[
                          "date-day",
                          cell.outside && "is-outside",
                          sameDay(cell, today) && "is-today",
                          isSelected && "is-selected",
                        ]
                          .filter(Boolean)
                          .join(" ")}
                        aria-pressed={isSelected}
                        onClick={() => pickDay(cell)}
                      >
                        {cell.day}
                      </button>
                    );
                  })}
                </div>
              </>
            ) : (
              <div className="date-months">
                {MONTHS[lang].map((label, index) => (
                  <button
                    type="button"
                    key={label}
                    className={[
                      "date-month",
                      selected &&
                        selected.year === visible.year &&
                        selected.month === index &&
                        "is-selected",
                      today.year === visible.year && today.month === index && "is-today",
                    ]
                      .filter(Boolean)
                      .join(" ")}
                    onClick={() => {
                      setVisible((v) => ({ ...v, month: index }));
                      setView("days");
                    }}
                  >
                    {label}
                  </button>
                ))}
              </div>
            )}

            {withTime && view === "days" && (
              <div className="date-time-row">
                <span>{t("datepicker_time")}</span>
                <div className="date-time-selects" dir="ltr">
                  <select
                    aria-label={t("datepicker_hour")}
                    value={selected && selected.hour !== null ? selected.hour : today.hour}
                    onChange={(e) => setTime("hour", e.target.value)}
                  >
                    {Array.from({ length: 24 }, (_, h) => (
                      <option key={h} value={h}>
                        {pad(h)}
                      </option>
                    ))}
                  </select>
                  <span>:</span>
                  <select
                    aria-label={t("datepicker_minute")}
                    value={selected && selected.minute !== null ? selected.minute : today.minute}
                    onChange={(e) => setTime("minute", e.target.value)}
                  >
                    {Array.from({ length: 60 }, (_, m) => (
                      <option key={m} value={m}>
                        {pad(m)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            )}

            <div className="date-popover-footer">
              <button type="button" className="date-link-btn" onClick={goToday}>
                {withTime ? t("datepicker_now") : t("datepicker_today")}
              </button>

              {!withTime && value && (
                <button
                  type="button"
                  className="date-link-btn is-muted"
                  onClick={() => {
                    emit("");
                    close();
                  }}
                >
                  {t("datepicker_clear")}
                </button>
              )}

              {withTime && (
                <button type="button" className="date-done-btn" onClick={() => close()}>
                  {t("datepicker_done")}
                </button>
              )}
            </div>
          </div>,
          document.body
        )}
    </span>
  );
}

export default DateInput;
