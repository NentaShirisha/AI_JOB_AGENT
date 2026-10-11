import type { JobSearchFilters, JobSort, PostedWithin } from "../services/jobService";

export const DEFAULT_FILTERS: JobSearchFilters = { posted_within: "30", sort: "relevance" };

const postedOptions: [PostedWithin, string][] = [
  ["1", "Past 24 hours"],
  ["3", "Past 3 days"],
  ["7", "Past week"],
  ["30", "Past month"],
  ["any", "Any time"],
];

const selectClass = "input";

export default function JobFilters({
  value,
  onChange,
  disabled,
}: {
  value: JobSearchFilters;
  onChange: (filters: JobSearchFilters) => void;
  disabled?: boolean;
}) {
  return (
    <>
      <label className="block">
        <span className="label">Date posted</span>
        <select
          value={value.posted_within}
          disabled={disabled}
          onChange={(event) => onChange({ ...value, posted_within: event.target.value as PostedWithin })}
          className={selectClass}
        >
          {postedOptions.map(([option, label]) => (
            <option key={option} value={option}>{label}</option>
          ))}
        </select>
      </label>
      <label className="block">
        <span className="label">Sort by</span>
        <select
          value={value.sort}
          disabled={disabled}
          onChange={(event) => onChange({ ...value, sort: event.target.value as JobSort })}
          className={selectClass}
        >
          <option value="relevance">Best match</option>
          <option value="date">Newest first</option>
        </select>
      </label>
    </>
  );
}
