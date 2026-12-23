import { afterEach, expect, it, vi } from "vitest";
import { act, cleanup, render, screen } from "@testing-library/react";
import { Activity, bytes, duration } from "./Activity";
import type { Activity as ActivityData, RunCall } from "./api";

const call: RunCall = {schema: "finassist.run-status/1", run_id: "0".repeat(32), command: "review", provider: "openai", model: "synthetic-model",
  state: "running", phase: "waiting", code: null, billing: "unknown", started_at: "2026-12-10T10:00:00+00:00", updated_at: "2026-12-10T10:02:00+00:00",
  last_activity_at: "2026-12-10T10:00:01+00:00", elapsed_seconds: 120, idle_seconds: 119, bytes_received: 0, input_tokens: null, output_tokens: null, status_write_seconds: 2};
const trace = {rule_version: 1, entries: [{id: "synthetic.tax.wash-sale", pack: "synthetic-pack", layer: "repository", score: 3, reasons: ["keyword 'wash sale' in src/lots.py"], always: false}]};
const finished = {run_id: "1".repeat(32), outcome: "completed", code: null, elapsed_ms: 95_000, bytes_received: 2048, billing: "settled",
  recorded_at: "2026-12-10T09:00:00+00:00", profile: "general", knowledge: trace};
let replies: ActivityData[];
let paths: {path: string; token: string | undefined}[];

function serve(...documents: ActivityData[]) {
  replies = documents; paths = [];
  vi.stubGlobal("fetch", vi.fn(async (path: string, options: RequestInit = {}) => {
    paths.push({path, token: (options.headers as Record<string, string>)["X-Finassist-Token"]});
    const body = replies.length > 1 ? replies.shift() : replies[0];
    return new Response(JSON.stringify(body), {status: 200, headers: {"Content-Type": "application/json"}});
  }));
}
afterEach(() => {cleanup(); vi.useRealTimers(); vi.unstubAllGlobals();});

it("formats durations and sizes the way the CLI line does", () => {
  expect([duration(45), duration(125), duration(3780)]).toEqual(["45s", "2m05s", "1h03m"]);
  expect([bytes(512), bytes(1536), bytes(3 * 1024 * 1024)]).toEqual(["512 B", "1.5 KB", "3.0 MB"]);
});

it("shows a running call's phase and polls with the session token until it finishes", async () => {
  vi.useFakeTimers({shouldAdvanceTime: true});
  serve({status: {call, responding: true, seconds_since_update: 1}, recent: []},
        {status: {call: {...call, state: "completed", phase: "validating", billing: "settled", bytes_received: 2048}, responding: null, seconds_since_update: 3}, recent: [finished]});
  render(<Activity token="synthetic-session" />);
  expect(await screen.findByText("Waiting for the model")).toBeInTheDocument();
  expect(screen.getByText(/A slow response can still time out/)).toBeInTheDocument();
  expect(screen.getByText("2m01s")).toBeInTheDocument();
  await act(async () => { await vi.advanceTimersByTimeAsync(2100); });
  expect(await screen.findByText("Finished")).toBeInTheDocument();
  expect(screen.getByRole("cell", {name: "1m35s"})).toBeInTheDocument();
  expect(screen.getByText("1 entry")).toBeInTheDocument();
  expect(screen.getByText(/\(synthetic-pack, repository\)/)).toBeInTheDocument();
  expect(screen.getByText(/keyword 'wash sale' in src\/lots.py/)).toBeInTheDocument();
  await act(async () => { await vi.advanceTimersByTimeAsync(6000); });
  expect(paths).toHaveLength(2);  // a finished call is not polled again
  expect(paths.every(row => row.path === "/api/activity" && row.token === "synthetic-session")).toBe(true);
});

it("says billing is unknown after an interruption and warns when a running call stopped reporting", async () => {
  serve({status: {call: {...call, state: "interrupted", code: "interrupted"}, responding: null, seconds_since_update: 5}, recent: []});
  render(<Activity token="synthetic-session" />);
  expect(await screen.findByText("Billing unknown.")).toBeInTheDocument();
  cleanup();
  serve({status: {call, responding: false, seconds_since_update: 600}, recent: []});
  render(<Activity token="synthetic-session" />);
  expect(await screen.findByText("No update for 10m00s.")).toBeInTheDocument();
});

it("says when a finished call ended and keeps the billing hint for a completed call that never settled", async () => {
  serve({status: {call: {...call, state: "completed", phase: "validating", elapsed_seconds: 95, idle_seconds: 1}, responding: null, seconds_since_update: 7200}, recent: []});
  render(<Activity token="synthetic-session" />);
  expect(await screen.findByText("Billing unknown.")).toBeInTheDocument();
  expect(screen.getByText("1m35s")).toBeInTheDocument();
  expect(screen.getByText("2h00m ago")).toBeInTheDocument();
});

it("explains an empty state folder", async () => {
  serve({status: {call: null, responding: null, seconds_since_update: null}, recent: []});
  render(<Activity token="synthetic-session" />);
  expect(await screen.findByText(/No model call recorded/)).toBeInTheDocument();
  expect(screen.getByText(/No finished model calls/)).toBeInTheDocument();
});
