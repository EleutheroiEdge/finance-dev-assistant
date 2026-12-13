import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { Knowledge } from "./Knowledge";
import type { KnowledgeEntry, KnowledgeOverview, KnowledgeSummary } from "./api";

const summary = (id: string, changes: Partial<KnowledgeSummary> = {}): KnowledgeSummary => ({id, title: `Title of ${id}`, kind: "regulation",
  authority_rank: 2, authority: "SEC", status: "verified", pack: "house", layer: "organisation", topics: ["ops"], review_by: "2027-06-30",
  disabled: false, stale: false, ...changes});
const entries = [summary("us.irc.1091", {kind: "statute", authority_rank: 1, authority: "IRS", topics: ["tax"]}),
  summary("acme.rule.stale", {stale: true}), summary("example.reference-data", {kind: "concept", authority_rank: 6, status: "draft", pack: "example", layer: "built-in", stale: true})];
const overview: KnowledgeOverview = {
  listing: {as_of: "2026-12-10", enabled: true, entries: 3, issues: 0, overrides: [], disabled: [], always: [], unknown_disabled: [],
    packs: [{id: "house", title: "House rules", version: "1.0.0", layer: "organisation", sha256: "a".repeat(64), description: "Synthetic", entries: 2, by_status: {draft: 0, verified: 2, superseded: 0}},
            {id: "example", title: "Example pack", version: "0.1.0", layer: "built-in", sha256: "b".repeat(64), description: "Synthetic", entries: 1, by_status: {draft: 1, verified: 0, superseded: 0}}]},
  entries,
  settings: {paths: {value: ["packs/house"], source: "configuration"}, enabled: {value: true, source: "default"}},
  format: {kinds: ["concept", "regulation", "statute"], statuses: ["draft", "verified", "superseded"]},
};
const detail: KnowledgeEntry = {...entries[0], pack_version: "1.0.0", sha256: "c".repeat(64), ineligible: null, stale_reasons: [],
  meta: {citation: "26 U.S.C. 1091", sources: [{title: "Statute text", url: "https://example.org/1091"}, {title: "Local note", url: "file:///etc/passwd"}]},
  body: "## In short\nSynthetic text."};
let paths: {path: string; token: string | undefined}[];

/** Answers `routes`; a path in `refused` is answered with that error, and any other path as an unknown entry. */
function serve(routes: Record<string, unknown>, refused: Record<string, {code: string; kind?: string}> = {}) {
  paths = [];
  vi.stubGlobal("fetch", vi.fn(async (path: string, options: RequestInit = {}) => {
    paths.push({path, token: (options.headers as Record<string, string>)["X-Finassist-Token"]});
    const body = refused[path] ? undefined : routes[path];
    return {ok: body !== undefined, json: async () => body ?? refused[path] ?? {code: "knowledge_entry_unknown"}} as Response;
  }));
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("lists packs, entries and where each setting came from", async () => {
  serve({"/api/knowledge": overview});
  render(<Knowledge token="synthetic-session" />);
  expect(await screen.findByText(/House rules/)).toBeInTheDocument();
  expect(screen.getByText("3 of 3 entries")).toBeInTheDocument();
  const settings = screen.getAllByRole("table").at(-1)!;  // the effective settings come last
  expect(within(settings).getByText("knowledge.paths").closest("tr")).toHaveTextContent("Configuration file");
  expect(within(settings).getByText("knowledge.enabled").closest("tr")).toHaveTextContent("Default");
  expect(paths.every(row => row.token === "synthetic-session")).toBe(true);
});

it("filters by kind, pack, layer, status and staleness", async () => {
  serve({"/api/knowledge": overview});
  render(<Knowledge token="synthetic-session" />);
  await screen.findByText("3 of 3 entries");
  fireEvent.change(screen.getByLabelText("Kind"), {target: {value: "statute"}});
  expect(screen.getByText("1 of 3 entries")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Kind"), {target: {value: ""}});
  fireEvent.change(screen.getByLabelText("Layer"), {target: {value: "built-in"}});
  expect(screen.getByText("1 of 3 entries")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Layer"), {target: {value: ""}});
  fireEvent.change(screen.getByLabelText("Pack"), {target: {value: "house"}});
  fireEvent.click(screen.getByLabelText("Needs updating only"));
  expect(screen.getByText("1 of 3 entries")).toBeInTheDocument();
  expect(screen.getByText("acme.rule.stale")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Status"), {target: {value: "draft"}});
  expect(screen.getByText("No entries match.")).toBeInTheDocument();
});

it("searches on the server and keeps the text in the path, not a query string", async () => {
  serve({"/api/knowledge": overview, "/api/knowledge/search/wash%20sale%2F%3F": {as_of: "2026-12-10", count: 1, entries: [entries[0]]}});
  render(<Knowledge token="synthetic-session" />);
  await screen.findByText("3 of 3 entries");
  fireEvent.change(screen.getByLabelText(/Search titles/), {target: {value: " wash sale/? "}});
  fireEvent.click(screen.getByRole("button", {name: "Search"}));
  expect(await screen.findByText("1 of 3 entries matching “wash sale/?”")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", {name: "Clear search"}));
  expect(screen.getByText("3 of 3 entries")).toBeInTheDocument();
});

it("opens one entry with its sources, linking only https", async () => {
  serve({"/api/knowledge": overview, "/api/knowledge/entries/us.irc.1091": detail});
  render(<Knowledge token="synthetic-session" />);
  fireEvent.click(await screen.findByRole("button", {name: "Title of us.irc.1091"}));
  const entry = await screen.findByRole("region", {name: "Knowledge entry"});
  expect(within(entry).getByRole("link", {name: "https://example.org/1091"})).toHaveAttribute("rel", "noreferrer noopener");
  expect(within(entry).queryByRole("link", {name: "file:///etc/passwd"})).toBeNull();
  expect(within(entry).getByText("26 U.S.C. 1091")).toBeInTheDocument();
  expect(within(entry).getByText(/Synthetic text/)).toBeInTheDocument();
});

it("explains an unknown entry and a knowledge set that is off", async () => {
  serve({"/api/knowledge": {...overview, listing: {...overview.listing, enabled: false}}});
  render(<Knowledge token="synthetic-session" />);
  expect(await screen.findByText("Knowledge is off.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", {name: "Title of acme.rule.stale"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("No knowledge entry has that id");
});

it("leaves an invalid configuration to the alert above every page", async () => {
  serve({}, {"/api/knowledge": {kind: "configuration", code: "configuration_invalid"}});
  render(<Knowledge token="synthetic-session" />);
  expect(await screen.findByRole("status")).toHaveTextContent("Knowledge is shown once the configuration file is valid.");
  expect(screen.queryByRole("alert")).toBeNull();
});

it("shows the list once the configuration is fixed and the app refreshes the page", async () => {
  serve({}, {"/api/knowledge": {kind: "configuration", code: "configuration_invalid"}});
  const view = render(<Knowledge key={0} token="synthetic-session" />);
  await screen.findByText("Knowledge is shown once the configuration file is valid.");
  serve({"/api/knowledge": overview});
  view.rerender(<Knowledge key={1} token="synthetic-session" />);  // "Refresh local data" changes the page's key
  expect(await screen.findByText("3 of 3 entries")).toBeInTheDocument();
  expect(screen.queryByText("Knowledge is shown once the configuration file is valid.")).toBeNull();
});

it("names a pack that cannot be read", async () => {
  serve({}, {"/api/knowledge": {code: "knowledge_pack_unavailable"}});
  render(<Knowledge token="synthetic-session" />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Check knowledge.paths");
});

it("drops a search error when the search is cleared, by the button or by an empty search", async () => {
  serve({"/api/knowledge": overview, "/api/knowledge/search/wash": {as_of: "2026-12-10", count: 1, entries: [entries[0]]}},
    {"/api/knowledge/search/refused": {code: "request_target_invalid"}});
  render(<Knowledge token="synthetic-session" />);
  await screen.findByText("3 of 3 entries");
  const field = screen.getByLabelText(/Search titles/);
  const run = (words: string) => { fireEvent.change(field, {target: {value: words}}); fireEvent.click(screen.getByRole("button", {name: "Search"})); };
  run("wash");
  await screen.findByText("1 of 3 entries matching “wash”");
  run("refused");
  expect(await screen.findByRole("alert")).toHaveTextContent("could not use that request address");
  fireEvent.click(screen.getByRole("button", {name: "Clear search"}));
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByText("3 of 3 entries")).toBeInTheDocument();
  run("refused");
  await screen.findByRole("alert");
  run("  ");
  expect(screen.queryByRole("alert")).toBeNull();
});

it("closes the open entry when another one cannot be opened", async () => {
  serve({"/api/knowledge": overview, "/api/knowledge/entries/us.irc.1091": detail});
  render(<Knowledge token="synthetic-session" />);
  fireEvent.click(await screen.findByRole("button", {name: "Title of us.irc.1091"}));
  await screen.findByRole("region", {name: "Knowledge entry"});
  fireEvent.click(screen.getByRole("button", {name: "Title of acme.rule.stale"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("No knowledge entry has that id");
  expect(screen.queryByRole("region", {name: "Knowledge entry"})).toBeNull();
});

it("skips a source that is not an object", async () => {
  const damaged = {...detail, meta: {sources: [null, "a note", 7, ["nested"], {title: "Statute text", url: "https://example.org/1091"}]}};
  serve({"/api/knowledge": overview, "/api/knowledge/entries/us.irc.1091": damaged});
  render(<Knowledge token="synthetic-session" />);
  fireEvent.click(await screen.findByRole("button", {name: "Title of us.irc.1091"}));
  const entry = await screen.findByRole("region", {name: "Knowledge entry"});
  expect(within(entry).getAllByRole("listitem")).toHaveLength(1);
  expect(within(entry).getByRole("link", {name: "https://example.org/1091"})).toBeInTheDocument();
});
