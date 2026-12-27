import { useState } from "react";
import type { ToolEvent } from "../types";

interface HowGenieWorksDrawerProps {
  events: ToolEvent[];
  total: number;
}

export function HowGenieWorksDrawer({ events, total }: HowGenieWorksDrawerProps) {
  const [open, setOpen] = useState(false);

  return (
    <div className="genie-drawer">
      <button
        type="button"
        className="genie-drawer-toggle"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
      >
        <div className="drawer-title-group">
          <span className="drawer-spark">✦</span>
          <span>How Genie works</span>
          <span className="drawer-count">{total} MCP calls</span>
        </div>
        <span className="drawer-chevron">{open ? "Hide" : "Show"}</span>
      </button>

      {open && (
        <div className="genie-drawer-body">
          {events.length > 0 ? (
            <div className="tool-event-list">
              {events.map((event, index) => (
                <div className="tool-event-row" key={`${event.tool}-${index}`}>
                  <span className={event.ok ? "dot good" : "dot bad"} />
                  <code>{event.tool}</code>
                  <small>{event.latency_ms} ms</small>
                </div>
              ))}
            </div>
          ) : (
            <p className="drawer-empty">
              Live MCP tool calls appear here whenever Genie queries the catalogue,
              cart, or order service.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
