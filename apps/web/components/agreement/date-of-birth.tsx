export function DateOfBirth({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <div>
      <label htmlFor="born" className="mb-1.5 block text-sm font-medium">
        Date of birth
      </label>
      <input
        id="born"
        type="date"
        required
        value={value}
        min="1900-01-01"
        max={new Date().toISOString().slice(0, 10)}
        onChange={(e) => onChange(e.target.value)}
        className="h-11 w-full rounded-md border border-rule-strong bg-surface px-3 text-base text-ink"
      />
      <p className="mt-1 text-xs text-muted">We check your age and don’t keep the date.</p>
    </div>
  );
}
