import React, { useEffect, useId, useRef, useState } from 'react';
import { Check, ChevronDown } from 'lucide-react';
import { VOICE_LANGUAGES, voiceLanguageOption } from './voiceLanguage';
import { useVoiceLanguage } from './useVoiceLanguage';

const upcomingLanguages = ['Gujarati', 'Kannada', 'Malayalam', 'Marathi', 'Odia', 'Punjabi', 'Tamil', 'Telugu'];

export const VoiceLanguageDropdown: React.FC = () => {
  const [value, setValue] = useVoiceLanguage();
  const [open, setOpen] = useState(false);
  const id = useId();
  const card = useRef<HTMLElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const options = useRef<HTMLDivElement>(null);
  const [auto, ...availableLanguages] = VOICE_LANGUAGES;
  const current = voiceLanguageOption(value);

  useEffect(() => {
    if (!open) return;
    const dismissOutside = (event: PointerEvent) => {
      if (event.target instanceof Node && !card.current?.contains(event.target)) setOpen(false);
    };
    document.addEventListener('pointerdown', dismissOutside);
    return () => document.removeEventListener('pointerdown', dismissOutside);
  }, [open]);

  function closeAndFocusTrigger() {
    setOpen(false);
    trigger.current?.focus();
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLElement>) {
    if (!open) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      closeAndFocusTrigger();
      return;
    }
    if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) return;
    const buttons = Array.from(options.current?.querySelectorAll<HTMLButtonElement>('button:enabled') ?? []);
    if (!buttons.length) return;
    event.preventDefault();
    const index = buttons.indexOf(document.activeElement as HTMLButtonElement);
    const last = buttons.length - 1;
    if (event.key === 'Home') buttons[0].focus();
    if (event.key === 'End') buttons[last].focus();
    if (event.key === 'ArrowDown') buttons[index === last ? 0 : index + 1].focus();
    if (event.key === 'ArrowUp') buttons[index <= 0 ? last : index - 1].focus();
  }

  function renderLanguage(option: (typeof VOICE_LANGUAGES)[number]) {
    const selected = option.id === value;
    return (
      <button
        key={option.id}
        type="button"
        aria-pressed={selected}
        onClick={() => {
          setValue(option.id);
          closeAndFocusTrigger();
        }}
        className={`flex min-h-11 w-full items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-left text-sm focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-(--itinerary-accent) ${
          selected
            ? 'bg-(--itinerary-accent-surface) text-(--itinerary-accent)'
            : 'text-(--color-text-primary) hover:bg-(--color-surface-elevated)'
        }`}
      >
        <span className="min-w-0 flex-1 font-semibold">
          {option.id === 'auto' ? option.label : option.spoken}
          {option.id === 'auto' && (
            <span className="block text-xs font-normal text-(--itinerary-muted)">Matches the language you speak</span>
          )}
        </span>
        {(option.id === 'hi' || option.id === 'bn') && (
          <span lang={option.id} className="text-xs text-(--itinerary-muted)">{option.label}</span>
        )}
        <Check aria-hidden="true" className={`h-4 w-4 shrink-0 ${selected ? '' : 'invisible'}`} />
      </button>
    );
  }

  return (
    <section ref={card} aria-labelledby={`${id}-label`} onKeyDown={handleKeyDown} className="rounded-2xl border border-(--itinerary-border) bg-(--color-surface) p-4 shadow-xs">
      <div className="flex items-center justify-between gap-2.5">
        <div className="min-w-0">
          <h3 id={`${id}-label`} className="text-base font-bold text-(--color-text-primary)">Voice language</h3>
          <p className="text-xs font-medium text-(--itinerary-muted)">Choose how the assistant speaks.</p>
        </div>
        <button
          ref={trigger}
          type="button"
          aria-labelledby={`${id}-label ${id}-value`}
          aria-expanded={open}
          aria-controls={`${id}-options`}
          onClick={() => setOpen(!open)}
          className="flex min-h-11 min-w-[88px] max-w-[54%] items-center justify-between gap-2.5 rounded-xl border border-(--itinerary-control-border) bg-(--color-surface-elevated) px-3 py-1.5 text-left text-sm font-semibold text-(--color-text-primary) hover:border-(--itinerary-accent) aria-expanded:border-(--itinerary-accent) focus-visible:outline-2 focus-visible:outline-(--itinerary-accent)"
        >
          <span id={`${id}-value`} className="min-w-0 wrap-anywhere">{value === 'auto' ? current.label : current.spoken}</span>
          <ChevronDown aria-hidden="true" className={`h-4 w-4 shrink-0 text-(--itinerary-muted) motion-safe:transition-transform ${open ? 'rotate-180' : ''}`} />
        </button>
      </div>
      <div ref={options} id={`${id}-options`} role="group" aria-labelledby={`${id}-label`} hidden={!open} className="mt-2 pt-1">
        {renderLanguage(auto)}
        <div role="group" aria-labelledby={`${id}-available`} className="mt-2 border-t border-(--itinerary-border) pt-2">
          <h4 id={`${id}-available`} className="mb-1 px-2.5 text-xs font-semibold text-(--itinerary-muted)">Available languages</h4>
          {availableLanguages.map(renderLanguage)}
        </div>
        <div role="group" aria-labelledby={`${id}-upcoming`} className="mt-2 border-t border-(--itinerary-border) pt-2">
          <h4 id={`${id}-upcoming`} className="mb-1 px-2.5 text-xs font-semibold text-(--itinerary-muted)">Coming soon</h4>
          <div className="grid grid-cols-2 gap-x-1.5">
            {upcomingLanguages.map(language => (
              <button key={language} type="button" disabled className="min-h-10 min-w-0 wrap-anywhere px-2.5 text-left text-sm text-(--itinerary-muted) opacity-75">
                {language}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
};
