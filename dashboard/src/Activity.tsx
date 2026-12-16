import { useEffect, useState } from "react";
import { explain, request, type Activity as ActivityData, type KnowledgeTrace, type RunCall } from "./api";
import { Timestamp } from "./Timestamp";

const phases: Record<string, string> = {preparing: "Preparing the request", sending: "Sending the request", waiting: "Waiting for the model",
  receiving: "Receiving the reply", validating: "Checking the reply"};
const outcomes: Record<string, string> = {running: "Running", completed: "Completed", failed: "Failed", stalled: "Connection stalled", interrupted: "Interrupted"};
const POLL_MS = 2000;

export function duration(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds));
  if (whole < 60) return `${whole}s`;
  const minutes = Math.floor(whole / 60);
  return minutes < 60 ? `${minutes}m${String(whole % 60).padStart(2, "0")}s` : `${Math.floor(minutes / 60)}h${String(minutes % 60).padStart(2, "0")}m`;
}
export function bytes(count: number): string {
  return count < 1024 ? `${count} B` : count < 1024 * 1024 ? `${(count / 1024).toFixed(1)} KB` : `${(count / 1024 / 1024).toFixed(1)} MB`;
}

/** The current or last model call, refreshed every two seconds while one runs, and the latest finished calls. */
export function Activity({token}: {token: string}) {
  const [data, setData] = useState<ActivityData | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      try {
        const value = await request<ActivityData>("/api/activity", token);
        if (!live) return;
        setData(value); setError("");
        if (value.status.call?.state === "running" && value.status.responding !== false) timer = setTimeout(poll, POLL_MS);
      } catch (failure) { if (live) setError(explain(failure)); }
    }
    void poll();
    return () => { live = false; if (timer) clearTimeout(timer); };
  }, [token]);
  if (error) return <div role="alert" className="alert">{error}</div>;
  if (!data) return <p>Loading local data…</p>;
  const {call, responding, seconds_since_update: since} = data.status;
  return <>
    <section className="card" aria-label="Model call status"><h2>Current or last model call</h2>
      {call ? <CallStatus call={call} responding={responding} since={since ?? 0} /> : <p>No model call recorded in this state folder yet. A review, proposal or gate run writes its progress here.</p>}
      <p className="help">The status file is rewritten every few seconds while a call waits. A slow model is not reported as stalled; only a connection that stops answering keep-alive probes is. The configured timeout still ends a call that takes longer.</p>
    </section>
    <section className="card"><h2>Recent model calls</h2>{data.recent.length ? <table><thead><tr><th>Finished (UTC)</th><th>Outcome</th><th className="num">Duration</th><th className="num">Received</th><th>Billing</th><th>Knowledge used</th></tr></thead>
      <tbody>{data.recent.map((row, index) => <tr key={`${row.recorded_at}-${index}`}><td><Timestamp value={row.recorded_at} /></td><td>{outcomes[row.outcome] ?? row.outcome}{row.code ? ` (${row.code})` : ""}</td>
        <td className="num">{duration(row.elapsed_ms / 1000)}</td><td className="num">{bytes(row.bytes_received)}</td><td>{row.billing === "settled" ? "Settled" : "Unknown: reconcile"}</td><td><KnowledgeUsed trace={row.knowledge} /></td></tr>)}</tbody></table>
      : <p>No finished model calls in the audit trail yet.</p>}</section>
  </>;
}

/** The knowledge a review's packet carried, as its audit record names it: entry, score and why it was chosen. */
function KnowledgeUsed({trace}: {trace: KnowledgeTrace | null}) {
  if (!trace) return <>None recorded</>;
  if (!trace.entries.length) return <>No entries selected</>;
  return <details><summary>{trace.entries.length} {trace.entries.length === 1 ? "entry" : "entries"}</summary><ul className="trace">
    {trace.entries.map(entry => <li key={entry.id}><code>{entry.id}</code>{entry.pack || entry.layer ? ` (${[entry.pack, entry.layer].filter(Boolean).join(", ")})` : ""}: {entry.always ? "always on" : entry.reasons.join("; ")}</li>)}</ul></details>;
}

function CallStatus({call, responding, since}: {call: RunCall; responding: boolean | null; since: number}) {
  // The rule of run_status.live_times: a running call has gone on since the file was written; a finished one's
  // times are final, so idle never exceeds elapsed.
  const running = call.state === "running";
  const grow = running ? since : 0;
  const elapsed = call.elapsed_seconds + grow, idle = call.idle_seconds + grow;
  const badge = running ? (responding === false ? "badge bad" : "badge ok") : call.state === "completed" ? "badge ok" : "badge bad";
  return <>
    <p><span className={badge}>{outcomes[call.state]}</span> <strong>{running ? phases[call.phase] : call.code ? call.code.replaceAll("_", " ") : "Finished"}</strong></p>
    <dl className="health">
      <div><dt>Elapsed</dt><dd>{duration(elapsed)}</dd></div>
      <div><dt>Received</dt><dd>{bytes(call.bytes_received)}</dd></div>
      {running ? <div><dt>Last activity</dt><dd>{duration(idle)} ago</dd></div> : <div><dt>Ended</dt><dd>{duration(since)} ago</dd></div>}
      <div><dt>Started</dt><dd><Timestamp value={call.started_at} /></dd></div>
      <div><dt>Provider and model</dt><dd>{call.provider}{call.model ? ` · ${call.model}` : ""}</dd></div>
      {call.command && <div><dt>Command</dt><dd>{call.command}</dd></div>}
      {(call.input_tokens !== null || call.output_tokens !== null) && <div><dt>Tokens</dt><dd>{call.input_tokens ?? "unknown"} in · {call.output_tokens ?? "unknown"} out</dd></div>}
    </dl>
    {running && responding === false && <div className="hint" role="note"><p><strong>No update for {duration(since)}.</strong> The process ended without recording an outcome. Reconcile the open charge with <code>finassist reconcile-budget</code> before retrying.</p></div>}
    {!running && call.billing === "unknown" && <div className="hint" role="note"><p><strong>Billing unknown.</strong> The provider may have charged for this call. Record the actual charge with <code>finassist reconcile-budget</code> before retrying.</p></div>}
  </>;
}
