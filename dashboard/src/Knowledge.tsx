import { type FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { ApiError, explain, request, type KnowledgeEntry, type KnowledgeOverview, type KnowledgeSearch, type KnowledgeSummary } from "./api";

/** Why `finassist knowledge check` lists an entry; an unknown reason is shown as its code. */
const reasons: Record<string, string> = {review_by_passed: "review date passed", effective_expired: "no longer in effect",
  official_source_missing: "no official source", draft: "draft, not verified"};
const text = (value: unknown) => value === null || value === undefined || value === "" ? "—" : typeof value === "object" ? JSON.stringify(value) : String(value);
const unique = (values: string[]) => [...new Set(values)].sort();
const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);

type Filters = {kind: string; pack: string; layer: string; status: string; stale: boolean};
const noFilters: Filters = {kind: "", pack: "", layer: "", status: "", stale: false};

/** The packs, their entries with search and filters, one entry's metadata and sources, and the effective knowledge
 * settings with where each came from: what `finassist knowledge list`, `search` and `show` report. Read-only. */
export function Knowledge({token}: {token: string}) {
  const [data, setData] = useState<KnowledgeOverview | null>(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<{text: string; ids: Set<string>} | null>(null);
  const [filters, setFilters] = useState<Filters>(noFilters);
  const [selected, setSelected] = useState<KnowledgeEntry | null>(null);
  // An invalid configuration file is already reported above every page: this page says only what it waits for.
  const [waiting, setWaiting] = useState(false);
  useEffect(() => { request<KnowledgeOverview>("/api/knowledge", token).then(setData)
    .catch(failure => failure instanceof ApiError && failure.kind === "configuration" ? setWaiting(true) : setError(explain(failure))); }, [token]);
  const choices = useMemo(() => ({
    pack: unique(data?.entries.map(entry => entry.pack) ?? []),
    layer: unique(data?.entries.map(entry => entry.layer) ?? []),
  }), [data]);
  const shown = useMemo(() => (data?.entries ?? []).filter(entry => (!matches || matches.ids.has(entry.id))
    && (!filters.kind || entry.kind === filters.kind) && (!filters.pack || entry.pack === filters.pack)
    && (!filters.layer || entry.layer === filters.layer) && (!filters.status || entry.status === filters.status)
    && (!filters.stale || entry.stale)), [data, matches, filters]);
  const set = (name: keyof Filters, value: string | boolean) => setFilters(current => ({...current, [name]: value}));

  function clear() { setQuery(""); setMatches(null); setError(""); }
  async function search(event: FormEvent) {
    event.preventDefault();
    const words = query.trim();
    if (!words) { clear(); return; }
    try {
      const found = await request<KnowledgeSearch>(`/api/knowledge/search/${encodeURIComponent(words)}`, token);
      setMatches({text: words, ids: new Set(found.entries.map(entry => entry.id))}); setError("");
    } catch (failure) { setError(explain(failure)); }
  }
  async function open(entry: KnowledgeSummary) {
    try { setSelected(await request<KnowledgeEntry>(`/api/knowledge/entries/${encodeURIComponent(entry.id)}`, token)); setError(""); }
    catch (failure) { setSelected(null); setError(explain(failure)); }
  }

  if (!data) return waiting ? <p role="status">Knowledge is shown once the configuration file is valid.</p>
    : error ? <div role="alert" className="alert">{error}</div> : <p>Loading local data…</p>;
  const listing = data.listing;
  return <>
    {error && <div role="alert" className="alert">{error}</div>}
    {!listing.enabled && <div className="hint" role="note"><p><strong>Knowledge is off.</strong> Reviews carry no reference knowledge while <code>knowledge.enabled</code> is false.</p></div>}
    <section className="card"><h2>Packs</h2>
      <p className="help">As of {listing.as_of}: {listing.entries} {listing.entries === 1 ? "entry" : "entries"}, {listing.issues} format {listing.issues === 1 ? "issue" : "issues"}{listing.issues ? " (run finassist knowledge validate)" : ""}.</p>
      {listing.packs.length ? <table><thead><tr><th className="wide">Pack</th><th className="num">Entries</th><th>By status</th></tr></thead><tbody>
        {listing.packs.map(pack => <tr key={`${pack.layer}/${pack.id}`}><td>{pack.title}<br /><code>{pack.id}</code> {pack.version}, {pack.layer}</td><td className="num">{pack.entries}</td>
          <td>{Object.entries(pack.by_status).filter(([, count]) => count).map(([name, count]) => `${count} ${name}`).join(", ") || "—"}</td></tr>)}</tbody></table> : <p>No knowledge packs found in the configured layers.</p>}
    </section>
    <section className="card" aria-label="Knowledge entries"><h2>Entries</h2>
      <form className="search" role="search" onSubmit={event => void search(event)}>
        <label className="field" htmlFor="knowledge-search">Search titles, citations, keywords and text
          <input id="knowledge-search" type="search" value={query} maxLength={200} onChange={event => setQuery(event.target.value)} /></label>
        <div className="actions"><button type="submit">Search</button>{matches && <button type="button" className="secondary" onClick={clear}>Clear search</button>}</div>
      </form>
      <div className="grid filters">
        <Choice id="knowledge-kind" label="Kind" any="Any kind" value={filters.kind} options={data.format.kinds} onChange={value => set("kind", value)} />
        <Choice id="knowledge-pack" label="Pack" any="Any pack" value={filters.pack} options={choices.pack} onChange={value => set("pack", value)} />
        <Choice id="knowledge-layer" label="Layer" any="Any layer" value={filters.layer} options={choices.layer} onChange={value => set("layer", value)} />
        <Choice id="knowledge-status" label="Status" any="Any status" value={filters.status} options={data.format.statuses} onChange={value => set("status", value)} />
        <label className="checkbox"><input type="checkbox" checked={filters.stale} onChange={event => set("stale", event.target.checked)} />Needs updating only</label>
      </div>
      <p className="help" role="status">{shown.length} of {data.entries.length} entries{matches ? ` matching “${matches.text}”` : ""}</p>
      {shown.length ? <table><thead><tr><th className="wide">Entry</th><th>Status</th></tr></thead><tbody>
        {shown.map(entry => <tr key={entry.id}><td><button type="button" className="link" onClick={() => void open(entry)}>{entry.title}</button><br /><code>{entry.id}</code>
          <br />{entry.kind}, rank {entry.authority_rank}{entry.authority ? ` (${entry.authority})` : ""}; {entry.pack}, {entry.layer}</td>
          <td>{entry.status}{entry.stale ? ", needs updating" : ""}{entry.disabled ? ", disabled" : ""}<br />review by {entry.review_by}</td></tr>)}</tbody></table> : <p>No entries match.</p>}
    </section>
    {selected && <EntryDetail entry={selected} onClose={() => setSelected(null)} />}
    <section className="card"><h2>Effective knowledge settings</h2><table><thead><tr><th>Setting</th><th>Value</th><th>Source</th></tr></thead><tbody>
      {Object.entries(data.settings).sort(([left], [right]) => left.localeCompare(right)).map(([name, row]) => <tr key={name}><th><code>knowledge.{name}</code></th><td><code>{text(row.value)}</code></td><td>{row.source === "default" ? "Default" : "Configuration file"}</td></tr>)}</tbody></table>
      <p className="help">Knowledge is reference data for the reviewer: it cannot change the reviewer's rules. Nothing on this page edits a pack or a setting.</p></section>
  </>;
}

function Choice({id, label, any, value, options, onChange}: {id: string; label: string; any: string; value: string; options: string[]; onChange: (value: string) => void}) {
  return <label className="field" htmlFor={id}>{label}<select id={id} value={value} onChange={event => onChange(event.target.value)}>
    <option value="">{any}</option>{options.map(option => <option key={option}>{option}</option>)}</select></label>;
}

function EntryDetail({entry, onClose}: {entry: KnowledgeEntry; onClose: () => void}) {
  const sources = Array.isArray(entry.meta.sources) ? entry.meta.sources.filter(isRecord) : [];
  const heading = useRef<HTMLHeadingElement>(null);
  // The entry opens below the list: move focus there, so a keyboard or a phone user lands on it.
  useEffect(() => { heading.current?.focus(); }, [entry.id]);
  return <section className="card" aria-label="Knowledge entry"><h2 ref={heading} tabIndex={-1}>{entry.title}</h2>
    <p><code>{entry.id}</code></p>
    <dl className="health">
      <div><dt>Kind and authority</dt><dd>{entry.kind}, rank {entry.authority_rank}{entry.authority ? ` (${entry.authority})` : ""}</dd></div>
      <div><dt>Citation</dt><dd>{text(entry.meta.citation)}</dd></div>
      <div><dt>Status</dt><dd>{entry.status}{entry.disabled ? ", disabled in the configuration" : ""}</dd></div>
      <div><dt>Pack</dt><dd>{entry.pack} {entry.pack_version} ({entry.layer})</dd></div>
      <div><dt>Review by</dt><dd>{entry.review_by}</dd></div>
      <div><dt>Used in reviews</dt><dd>{entry.ineligible ? `No: ${entry.ineligible.replaceAll("_", " ")}` : "Yes, when the router chooses it"}</dd></div>
      <div><dt>Needs updating</dt><dd>{entry.stale_reasons.length ? entry.stale_reasons.map(reason => reasons[reason] ?? reason).join(", ") : "No"}</dd></div>
      <div><dt>Topics</dt><dd>{entry.topics.join(", ") || "—"}</dd></div>
      <div><dt>Content hash</dt><dd><code>{entry.sha256.slice(0, 16)}</code></dd></div>
    </dl>
    <h3>Sources</h3>{sources.length ? <ul className="sources">{sources.map((source, index) => <li key={index}>{text(source.title)}: {typeof source.url === "string" && source.url.startsWith("https://")
      ? <a href={source.url} target="_blank" rel="noreferrer noopener">{source.url}</a> : text(source.url)}{source.retrieved ? ` (retrieved ${text(source.retrieved)})` : ""}</li>)}</ul> : <p>No sources listed.</p>}
    <h3>Text</h3><pre className="entry-text">{entry.body}</pre>
    <div className="actions"><button type="button" className="secondary" onClick={onClose}>Close entry</button></div>
  </section>;
}
