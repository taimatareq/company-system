import { act } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import i18n from "../../i18n";
import DateInput, {
  buildValue,
  formatDisplay,
  monthGrid,
  parseValue,
} from "./DateInput";

describe("DateInput helpers", () => {
  test("parses and rebuilds the native value formats", () => {
    expect(parseValue("2026-12-22")).toEqual({
      year: 2026, month: 11, day: 22, hour: null, minute: null,
    });
    expect(parseValue("2026-01-05T07:09")).toMatchObject({ hour: 7, minute: 9 });
    expect(parseValue("")).toBeNull();
    expect(parseValue("22/12/2026")).toBeNull();

    expect(buildValue({ year: 2026, month: 0, day: 5 }, false)).toBe("2026-01-05");
    expect(buildValue({ year: 2026, month: 0, day: 5, hour: 7, minute: 9 }, true))
      .toBe("2026-01-05T07:09");
  });

  test("shows day/month/year and optional time", () => {
    expect(formatDisplay("2026-12-22", false)).toBe("22/12/2026");
    expect(formatDisplay("2026-12-22T14:30", true)).toBe("22/12/2026  14:30");
    expect(formatDisplay("", false)).toBe("");
  });

  test("month grid starts on the configured weekday", () => {
    // 1 December 2026 is a Tuesday.
    const saturdayFirst = monthGrid(2026, 11, 6);
    expect(saturdayFirst).toHaveLength(42);
    expect(saturdayFirst[0]).toMatchObject({ month: 10, day: 28, outside: true });
    expect(saturdayFirst[3]).toMatchObject({ month: 11, day: 1, outside: false });

    const sundayFirst = monthGrid(2026, 11, 0);
    expect(sundayFirst[2]).toMatchObject({ month: 11, day: 1 });
  });
});

describe("DateInput component", () => {
  beforeEach(async () => {
    await act(() => i18n.changeLanguage("en"));
  });

  test("picking a day sends the native date format and closes", () => {
    const onChange = jest.fn();
    render(<DateInput type="date" value="2026-12-22" onChange={onChange} />);

    const field = screen.getByDisplayValue(/22\/12\/2026/);
    fireEvent.click(field);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("December 2026")).toBeInTheDocument();

    fireEvent.click(document.querySelector('[data-day="2026-11-15"]'));
    expect(onChange).toHaveBeenCalledWith({ target: { value: "2026-12-15", name: undefined } });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  test("datetime keeps the chosen time when the day changes", () => {
    const onChange = jest.fn();
    render(
      <DateInput type="datetime-local" value="2026-12-22T14:30" onChange={onChange} />
    );
    fireEvent.click(screen.getByDisplayValue(/14:30/));
    fireEvent.click(document.querySelector('[data-day="2026-11-10"]'));
    expect(onChange).toHaveBeenLastCalledWith({
      target: { value: "2026-12-10T14:30", name: undefined },
    });
    // stays open to allow setting the time
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    const [hour, minute] = document.querySelectorAll(".date-time-selects select");
    expect(hour.value).toBe("14");
    expect(minute.value).toBe("30");
    fireEvent.change(minute, { target: { value: "45" } });
    expect(onChange).toHaveBeenLastCalledWith({
      target: { value: "2026-12-22T14:45", name: undefined },
    });
  });

  test("clear empties a date filter; disabled never opens", () => {
    const onChange = jest.fn();
    const { rerender } = render(
      <DateInput type="date" value="2026-12-22" onChange={onChange} />
    );
    fireEvent.click(screen.getByDisplayValue(/22\/12\/2026/));
    fireEvent.click(screen.getByText("Clear"));
    expect(onChange).toHaveBeenLastCalledWith({ target: { value: "", name: undefined } });

    rerender(<DateInput type="date" value="2026-12-22" onChange={onChange} disabled />);
    fireEvent.click(screen.getByDisplayValue(/22\/12\/2026/));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  test("Arabic shows Levantine month names and starts on Saturday", async () => {
    await act(() => i18n.changeLanguage("ar"));
    render(<DateInput type="date" value="2026-12-22" onChange={() => {}} />);
    fireEvent.click(screen.getByDisplayValue(/22\/12\/2026/));
    expect(screen.getByText("كانون الأول 2026")).toBeInTheDocument();
    const weekdays = document.querySelectorAll(".date-weekdays span");
    expect(weekdays[0].textContent).toBe("سبت");
  });
});
