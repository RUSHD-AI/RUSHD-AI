import { Children, useEffect, useMemo, useRef, useState } from 'react'
import { DayPicker } from '@daypicker/react'
import '@daypicker/react/style.css'
import { arSA } from '@daypicker/react/locale/ar-SA'
import { enGB } from '@daypicker/react/locale/en-GB'

const CALENDAR_START = new Date(2012, 0, 1)
const CALENDAR_END = new Date(2015, 11, 1)
const DATA_YEARS = [2012, 2013, 2014, 2015]
const DEFAULT_MONTH = new Date(2015, 5, 1)

function parseISODate(value) {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return undefined

  const [year, month, day] = value.split('-').map(Number)
  const date = new Date(year, month - 1, day, 12)

  if (
    date.getFullYear() !== year ||
    date.getMonth() !== month - 1 ||
    date.getDate() !== day
  ) return undefined

  return date
}

function toISODate(date) {
  if (!date || Number.isNaN(date.getTime())) return ''
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function formatDate(value, isArabic) {
  const date = parseISODate(value)
  if (!date) return ''

  const locale = isArabic ? 'ar-SA-u-ca-gregory-nu-latn' : 'en-GB'
  return new Intl.DateTimeFormat(locale, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

function clampCalendarMonth(value, numberOfMonths) {
  const month = new Date(value.getFullYear(), value.getMonth(), 1)
  const minimum = new Date(CALENDAR_START.getFullYear(), CALENDAR_START.getMonth(), 1)
  const maximum = new Date(
    CALENDAR_END.getFullYear(),
    CALENDAR_END.getMonth() - numberOfMonths + 1,
    1,
  )

  if (month < minimum) return minimum
  if (month > maximum) return maximum
  return month
}

function CalendarIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <rect x="3.5" y="5" width="17" height="15.5" rx="3" />
      <path d="M7.5 3.5v3M16.5 3.5v3M3.5 9.5h17M8 13h.01M12 13h.01M16 13h.01M8 16.5h.01M12 16.5h.01" />
    </svg>
  )
}


function RushdCalendarSelect({
  children,
  value,
  onChange,
  disabled,
  className,
  'aria-label': ariaLabel,
}) {
  const options = useMemo(
    () =>
      Children.toArray(children).map((child) => ({
        value: String(child.props.value ?? ''),
        label: child.props.children,
        disabled: Boolean(child.props.disabled),
      })),
    [children],
  )

  const selectedValue = String(value ?? '')

  const selectedIndex = options.findIndex(
    (option) => option.value === selectedValue,
  )

  const selectedOption = options[selectedIndex]

  const [isOpen, setIsOpen] = useState(false)

  const [activeIndex, setActiveIndex] = useState(
    selectedIndex >= 0 ? selectedIndex : 0,
  )

  const rootRef = useRef(null)
  const triggerRef = useRef(null)
  const optionRefs = useRef([])

  const enabledIndexes = options.reduce((indexes, option, index) => {
    if (!option.disabled) {
      indexes.push(index)
    }

    return indexes
  }, [])

  useEffect(() => {
    if (!isOpen) return undefined

    const handleOutsidePointer = (event) => {
      if (!rootRef.current?.contains(event.target)) {
        setIsOpen(false)
      }
    }

    document.addEventListener('pointerdown', handleOutsidePointer)

    return () => {
      document.removeEventListener('pointerdown', handleOutsidePointer)
    }
  }, [isOpen])

  useEffect(() => {
    if (isOpen && activeIndex >= 0) {
      optionRefs.current[activeIndex]?.focus()
    }
  }, [isOpen, activeIndex])

  function openDropdown() {
    const initialIndex =
      selectedIndex >= 0 && !options[selectedIndex]?.disabled
        ? selectedIndex
        : (enabledIndexes[0] ?? -1)

    setActiveIndex(initialIndex)
    setIsOpen(true)
  }

  function chooseOption(option) {
    if (!option || option.disabled) return

    const target = {
      value: option.value,
    }

    onChange?.({
      target,
      currentTarget: target,
    })

    setIsOpen(false)

    triggerRef.current?.focus()
  }

  function moveActiveOption(direction) {
    if (enabledIndexes.length === 0) return

    const currentPosition = enabledIndexes.indexOf(activeIndex)

    const nextPosition =
      currentPosition < 0
        ? direction > 0
          ? 0
          : enabledIndexes.length - 1
        : (
            currentPosition + direction + enabledIndexes.length
          ) % enabledIndexes.length

    setActiveIndex(enabledIndexes[nextPosition])
  }

  function handleOptionKeyDown(event) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      moveActiveOption(1)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      moveActiveOption(-1)
    } else if (event.key === 'Home') {
      event.preventDefault()

      if (enabledIndexes.length) {
        setActiveIndex(enabledIndexes[0])
      }
    } else if (event.key === 'End') {
      event.preventDefault()

      if (enabledIndexes.length) {
        setActiveIndex(enabledIndexes[enabledIndexes.length - 1])
      }
    } else if (event.key === 'Escape') {
      event.preventDefault()
      setIsOpen(false)
      triggerRef.current?.focus()
    } else if (event.key === 'Tab') {
      setIsOpen(false)
    }
  }

  return (
    <div
      ref={rootRef}
      className="rdp-custom-dropdown"
      data-open={isOpen ? 'true' : 'false'}
    >
      <button
        ref={triggerRef}
        type="button"
        className={`rdp-custom-dropdown-trigger ${className || ''}`}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        aria-label={ariaLabel || 'Calendar selection'}
        disabled={disabled}
        onClick={() => {
          if (disabled) return

          if (isOpen) {
            setIsOpen(false)
          } else {
            openDropdown()
          }
        }}
        onKeyDown={(event) => {
          if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault()
            openDropdown()
          }
        }}
      >
        <span className="rdp-custom-dropdown-value">
          {selectedOption?.label ?? selectedValue}
        </span>

        <svg
          className="rdp-custom-dropdown-chevron"
          viewBox="0 0 20 20"
          aria-hidden="true"
          focusable="false"
        >
          <path d="m5 7 5 5 5-5" />
        </svg>
      </button>

      {isOpen && (
        <div
          className="rdp-custom-dropdown-menu"
          role="listbox"
          aria-label={ariaLabel || 'Calendar options'}
        >
          {options.map((option, index) => {
            const isSelected = option.value === selectedValue

            return (
              <button
                key={option.value}
                ref={(element) => {
                  optionRefs.current[index] = element
                }}
                type="button"
                role="option"
                aria-selected={isSelected}
                disabled={option.disabled}
                tabIndex={0}
                className={[
                  'rdp-custom-dropdown-option',
                  isSelected ? 'is-selected' : '',
                ].filter(Boolean).join(' ')}
                onClick={() => chooseOption(option)}
                onMouseEnter={() => {
                  if (!option.disabled) {
                    setActiveIndex(index)
                  }
                }}
                onKeyDown={handleOptionKeyDown}
              >
                <span>{option.label}</span>

                {isSelected && (
                  <svg
                    className="rdp-custom-dropdown-check"
                    viewBox="0 0 20 20"
                    aria-hidden="true"
                    focusable="false"
                  >
                    <path d="m4 10 4 4 8-8" />
                  </svg>
                )}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default function DateRangePicker({
  startDate,
  endDate,
  onStartDateChange,
  onEndDateChange,
  isArabic,
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [month, setMonth] = useState(() => (
    parseISODate(startDate) || parseISODate(endDate) || DEFAULT_MONTH
  ))
  const [isCompact, setIsCompact] = useState(() => (
    typeof window !== 'undefined'
      && window.matchMedia('(max-width: 640px)').matches
  ))
  const rootRef = useRef(null)

  const numberOfMonths = isCompact ? 1 : 2

  const labels = isArabic
    ? {
        from: '\u0645\u0646 \u062a\u0627\u0631\u064a\u062e',
        to: '\u0625\u0644\u0649 \u062a\u0627\u0631\u064a\u062e',
        startPlaceholder: '\u0627\u062e\u062a\u0631 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0628\u062f\u0627\u064a\u0629',
        endPlaceholder: '\u0627\u062e\u062a\u0631 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0646\u0647\u0627\u064a\u0629',
        title: '\u0627\u062e\u062a\u0631 \u0641\u062a\u0631\u0629 \u0627\u0644\u062a\u062d\u0644\u064a\u0644',
        hint: '\u0627\u062e\u062a\u0631 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0628\u062f\u0627\u064a\u0629\u060c \u062b\u0645 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0646\u0647\u0627\u064a\u0629.',
        presets: '\u0641\u062a\u0631\u0627\u062a \u0633\u0631\u064a\u0639\u0629',
        all: '\u0643\u0644 \u0627\u0644\u0641\u062a\u0631\u0629',
        close: '\u0625\u063a\u0644\u0627\u0642 \u0627\u0644\u062a\u0642\u0648\u064a\u0645',
        calendarLabel: '\u062a\u0642\u0648\u064a\u0645 \u0627\u062e\u062a\u064a\u0627\u0631 \u0641\u062a\u0631\u0629 \u0627\u0644\u0645\u0634\u062a\u0631\u064a\u0627\u062a',
        footer: '\u064a\u0645\u0643\u0646\u0643 \u062a\u063a\u064a\u064a\u0631 \u0627\u0644\u0634\u0647\u0631 \u0648\u0627\u0644\u0633\u0646\u0629 \u0645\u0628\u0627\u0634\u0631\u0629 \u0645\u0646 \u0627\u0644\u0642\u0648\u0627\u0626\u0645 \u0627\u0644\u0623\u0639\u0644\u0649.',
        periodLabel: '\u0627\u0644\u0641\u062a\u0631\u0629 \u0627\u0644\u0632\u0645\u0646\u064a\u0629',
        apply: '\u062a\u0637\u0628\u064a\u0642 \u0627\u0644\u0641\u062a\u0631\u0629',
        clear: '\u0645\u0633\u062d \u0627\u0644\u062a\u0648\u0627\u0631\u064a\u062e',
      }
    : {
        from: 'From date',
        to: 'To date',
        startPlaceholder: 'Choose start date',
        endPlaceholder: 'Choose end date',
        title: 'Select analysis period',
        hint: 'Choose a start date, then an end date.',
        presets: 'QUICK PERIODS',
        all: 'All available data',
        close: 'Close calendar',
        calendarLabel: 'Procurement date range calendar',
        footer: 'Change the month and year directly using the selectors above.',
        periodLabel: 'Analysis period',
        apply: 'Apply period',
        clear: 'Clear dates',
      }

  const selectedRange = useMemo(() => {
    const from = parseISODate(startDate)
    const to = parseISODate(endDate)
    return from || to ? { from, to } : undefined
  }, [startDate, endDate])

  useEffect(() => {
    const mediaQuery = window.matchMedia('(max-width: 640px)')

    function handleViewportChange(event) {
      setIsCompact(event.matches)
      setMonth((current) => clampCalendarMonth(current, event.matches ? 1 : 2))
    }

    mediaQuery.addEventListener('change', handleViewportChange)

    return () => {
      mediaQuery.removeEventListener('change', handleViewportChange)
    }
  }, [])

  useEffect(() => {
    if (!isOpen) return undefined

    function handlePointerDown(event) {
      if (!rootRef.current?.contains(event.target)) setIsOpen(false)
    }

    function handleKeyDown(event) {
      if (event.key === 'Escape') setIsOpen(false)
    }

    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)

    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen])

  function toggleCalendar() {
    if (!isOpen) {
      const selectedMonth = parseISODate(startDate) || parseISODate(endDate) || DEFAULT_MONTH
      setMonth(clampCalendarMonth(selectedMonth, numberOfMonths))
    }
    setIsOpen((current) => !current)
  }

  function handleRangeSelect(range) {
    if (!range?.from) {
      onStartDateChange('')
      onEndDateChange('')
      return
    }

    let from = range.from
    let to = range.to

    if (to && to < from) [from, to] = [to, from]

    onStartDateChange(toISODate(from))
    onEndDateChange(to ? toISODate(to) : '')

    if (!to) {
      setMonth(clampCalendarMonth(from, numberOfMonths))
    }
  }

  function applyRange() {
    if (startDate && endDate) {
      setIsOpen(false)
    }
  }

  function clearSelection() {
    onStartDateChange('')
    onEndDateChange('')
    setMonth(DEFAULT_MONTH)
  }

  function chooseYear(year) {
    onStartDateChange(`${year}-01-01`)
    onEndDateChange(`${year}-12-31`)
    setMonth(clampCalendarMonth(new Date(year, 0, 1), numberOfMonths))
    setIsOpen(false)
  }

  function chooseAllData() {
    onStartDateChange('')
    onEndDateChange('')
    setMonth(DEFAULT_MONTH)
    setIsOpen(false)
  }

  function isYearSelected(year) {
    return startDate === `${year}-01-01` && endDate === `${year}-12-31`
  }

  const direction = isArabic ? 'rtl' : 'ltr'

  return (
    <div className={'date-range-picker' + (isArabic ? ' is-rtl' : '')} ref={rootRef} dir={direction}>
      <div className="date-range-fields date-range-fields-single">
        <button
          type="button"
          className={'date-range-trigger' + (isOpen ? ' is-open' : '') + (!startDate && !endDate ? ' is-empty' : '')}
          onClick={toggleCalendar}
          aria-label={`${labels.title}: ${labels.from} ${formatDate(startDate, isArabic) || labels.startPlaceholder}, ${labels.to} ${formatDate(endDate, isArabic) || labels.endPlaceholder}`}
          aria-haspopup="dialog"
          aria-expanded={isOpen}
        >
          <span className="date-range-trigger-icon">
            <CalendarIcon />
          </span>

          <span className="date-range-trigger-content">
            <span className="date-range-trigger-label">{labels.periodLabel}</span>

            <span className="date-range-trigger-values">
              <span className="date-range-value">
                <small>{labels.from}</small>
                <strong className={!startDate ? 'is-empty' : ''}>
                  {formatDate(startDate, isArabic) || labels.startPlaceholder}
                </strong>
              </span>

              <span className="date-range-trigger-arrow" aria-hidden="true">
                {isArabic ? '\u2190' : '\u2192'}
              </span>

              <span className="date-range-value">
                <small>{labels.to}</small>
                <strong className={!endDate ? 'is-empty' : ''}>
                  {formatDate(endDate, isArabic) || labels.endPlaceholder}
                </strong>
              </span>
            </span>
          </span>

          <span className="date-range-trigger-caret" aria-hidden="true">?</span>
        </button>
      </div>

      {isOpen && (
        <div className="date-picker-popover" role="dialog" aria-label={labels.calendarLabel}>
          <div className="date-picker-heading">
            <div>
              <span className="date-picker-kicker">{labels.presets}</span>
              <h3>{labels.title}</h3>
              <p>{labels.hint}</p>
            </div>
            <button
              type="button"
              className="date-picker-close"
              onClick={() => setIsOpen(false)}
              aria-label={labels.close}
            >
              <span aria-hidden="true">?</span>
            </button>
          </div>

          <div className="date-picker-presets">
            <button
              type="button"
              className={'date-picker-preset date-picker-preset-all' + (!startDate && !endDate ? ' is-selected' : '')}
              onClick={chooseAllData}
            >
              {labels.all}
            </button>
            {DATA_YEARS.map((year) => (
              <button
                type="button"
                key={year}
                className={'date-picker-preset' + (isYearSelected(year) ? ' is-selected' : '')}
                onClick={() => chooseYear(year)}
              >
                {year}
              </button>
            ))}
          </div>

          <div className="date-picker-selection-summary">
            <div>
              <span>{labels.from}</span>
              <strong>{formatDate(startDate, isArabic) || '?'}</strong>
            </div>
            <div>
              <span>{labels.to}</span>
              <strong>{formatDate(endDate, isArabic) || '?'}</strong>
            </div>
          </div>

          <DayPicker
            mode="range"
            selected={selectedRange}
            onSelect={handleRangeSelect}
            resetOnSelect
            month={month}
            onMonthChange={setMonth}
            startMonth={CALENDAR_START}
            endMonth={CALENDAR_END}
            captionLayout="dropdown"
            navLayout="after"
            numberOfMonths={numberOfMonths}
            locale={isArabic ? arSA : enGB}
            dir={direction}
            lang={isArabic ? 'ar-SA' : 'en-GB'}
            numerals="latn"
            weekStartsOn={isArabic ? 0 : 1}
            className="penny-day-picker"
            components={{ Select: RushdCalendarSelect }}
            footer={labels.footer}
          />

          <div className="date-picker-actions">
            <button
              type="button"
              className="date-picker-action-clear"
              onClick={clearSelection}
            >
              {labels.clear}
            </button>

            <button
              type="button"
              className="date-picker-action-apply"
              onClick={applyRange}
              disabled={!startDate || !endDate}
            >
              {labels.apply}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
