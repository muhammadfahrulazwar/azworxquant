(() => {
  "use strict";

  async function api(path, opts = {}) {
    const headers = Object.assign(
      { "Content-Type": "application/json", "X-AQ-Local": "1" },
      opts.headers || {}
    );
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`${res.status}: ${txt}`);
    }
    return res.json();
  }

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v);
    }
    for (const c of children) {
      if (typeof c === "string") node.appendChild(document.createTextNode(c));
      else if (c) node.appendChild(c);
    }
    return node;
  }

  async function renderTradingTerminal(container) {
    container.innerHTML = "<p class='message'>Loading Trading Workstation…</p>";
    try {
      const [summary, connData, autoStatus, aiStatus] = await Promise.all([
        api("/api/trading/summary"),
        api("/api/trading/connectors"),
        api("/api/trading/autonomous/status"),
        api("/api/trading/ai-status"),
      ]);

      const modeBadge = el("span", {
        class: "badge",
        text: `MODE: ${summary.operating_mode.toUpperCase()}${summary.emergency_stopped ? " (EMERGENCY STOPPED)" : ""}`,
        style: "padding:4px 10px;border-radius:6px;background:#1e293b;color:#38bdf8;font-weight:600;",
      });

      const modeSelect = el("select", { id: "aq-mode-select" }, [
        el("option", { value: "manual", text: "Manual (Signals Only)" }),
        el("option", { value: "semi-auto", text: "Semi-Automatic (Approve Intents)" }),
        el("option", { value: "autonomous", text: "Autonomous (Paper / Demo)" }),
      ]);
      modeSelect.value = summary.operating_mode;
      modeSelect.addEventListener("change", async () => {
        await api("/api/trading/mode", {
          method: "POST",
          body: JSON.stringify({ mode: modeSelect.value }),
        });
        renderTradingTerminal(container);
      });

      const stopBtn = el("button", {
        text: "EMERGENCY STOP",
        style: "background:#dc2626;color:#fff;border:none;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;",
        onclick: async () => {
          await api("/api/trading/emergency-stop", { method: "POST", body: "{}" });
          renderTradingTerminal(container);
        },
      });

      const resetBtn = el("button", {
        text: "Reset Paper Account ($10k)",
        style: "background:#334155;color:#fff;border:none;padding:8px 12px;border-radius:6px;cursor:pointer;",
        onclick: async () => {
          await api("/api/trading/reset", {
            method: "POST",
            body: JSON.stringify({ starting_balance: "10000.00" }),
          });
          renderTradingTerminal(container);
        },
      });

      const statsGrid = el("div", {
        style: "display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0;",
      }, [
        el("div", { class: "card", style: "padding:12px;border:1px solid #334155;border-radius:8px;" }, [
          el("small", { text: "Equity" }),
          el("div", { text: `$${summary.equity}`, style: "font-size:1.3rem;font-weight:700;" }),
        ]),
        el("div", { class: "card", style: "padding:12px;border:1px solid #334155;border-radius:8px;" }, [
          el("small", { text: "Realized PnL" }),
          el("div", { text: `$${summary.realized_pnl}`, style: "font-size:1.3rem;font-weight:700;" }),
        ]),
        el("div", { class: "card", style: "padding:12px;border:1px solid #334155;border-radius:8px;" }, [
          el("small", { text: "Drawdown" }),
          el("div", { text: `${summary.drawdown_pct}%`, style: "font-size:1.3rem;font-weight:700;" }),
        ]),
        el("div", { class: "card", style: "padding:12px;border:1px solid #334155;border-radius:8px;" }, [
          el("small", { text: "Win Rate / PF" }),
          el("div", { text: `${summary.win_rate_pct}% / ${summary.profit_factor}`, style: "font-size:1.3rem;font-weight:700;" }),
        ]),
      ]);

      // Quick Signal / Order Execution bar
      const symInput = el("input", { value: "XAU/USD", style: "padding:6px;width:100px;" });
      const priceInput = el("input", { value: "2650.00", style: "padding:6px;width:100px;" });
      const qtyInput = el("input", { value: "0.5", style: "padding:6px;width:80px;" });
      const buyBtn = el("button", {
        text: "BUY",
        style: "background:#16a34a;color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;",
        onclick: async () => {
          await api("/api/trading/signal", {
            method: "POST",
            body: JSON.stringify({
              symbol: symInput.value,
              decision: "BUY",
              price: priceInput.value,
              qty: qtyInput.value,
              strategy: "S2",
              reason: "Operator/Workstation signal",
            }),
          });
          renderTradingTerminal(container);
        },
      });
      const sellBtn = el("button", {
        text: "SELL",
        style: "background:#ea580c;color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;",
        onclick: async () => {
          await api("/api/trading/signal", {
            method: "POST",
            body: JSON.stringify({
              symbol: symInput.value,
              decision: "SELL",
              price: priceInput.value,
              qty: qtyInput.value,
              strategy: "S2",
              reason: "Operator/Workstation signal",
            }),
          });
          renderTradingTerminal(container);
        },
      });

      const orderBar = el("div", {
        style: "display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px;border:1px solid #334155;border-radius:8px;margin-bottom:16px;",
      }, [
        el("strong", { text: "Order / Signal:" }),
        symInput,
        priceInput,
        qtyInput,
        buyBtn,
        sellBtn,
      ]);

      // Connectors table
      const connRows = connData.connectors.map((c) =>
        el("tr", {}, [
          el("td", { text: c.name }),
          el("td", { text: c.mode }),
          el("td", { text: c.connected ? "Connected" : "Unavailable" }),
          el("td", { text: c.status_text }),
        ])
      );
      const connTable = el("table", { style: "width:100%;border-collapse:collapse;margin-bottom:16px;" }, [
        el("thead", {}, [
          el("tr", {}, [
            el("th", { text: "Connector" }),
            el("th", { text: "Mode" }),
            el("th", { text: "Status" }),
            el("th", { text: "Detail" }),
          ]),
        ]),
        el("tbody", {}, connRows),
      ]);

      // Orders table (with Approve button for PENDING_APPROVAL)
      const orderRows = summary.orders.map((o) => {
        const actionCell = el("td", {});
        if (o.status === "PENDING_APPROVAL") {
          actionCell.appendChild(
            el("button", {
              text: "Approve",
              style: "background:#2563eb;color:#fff;border:none;padding:4px 10px;border-radius:4px;cursor:pointer;",
              onclick: async () => {
                await api("/api/trading/approve", {
                  method: "POST",
                  body: JSON.stringify({ order_id: o.order_id }),
                });
                renderTradingTerminal(container);
              },
            })
          );
        } else {
          actionCell.textContent = o.status;
        }
        return el("tr", {}, [
          el("td", { text: o.symbol }),
          el("td", { text: o.side }),
          el("td", { text: o.qty }),
          el("td", { text: o.price }),
          el("td", { text: o.strategy }),
          actionCell,
        ]);
      });

      const orderTable = el("table", { style: "width:100%;border-collapse:collapse;" }, [
        el("thead", {}, [
          el("tr", {}, [
            el("th", { text: "Symbol" }),
            el("th", { text: "Side" }),
            el("th", { text: "Qty" }),
            el("th", { text: "Price" }),
            el("th", { text: "Strategy" }),
            el("th", { text: "Status / Action" }),
          ]),
        ]),
        el("tbody", {}, orderRows),
      ]);

      const clearStopBtn = summary.emergency_stopped
        ? el("button", {
            id: "aq-clear-stop-btn",
            text: "Clear Emergency Stop",
            style: "background:#f59e0b;color:#111;border:none;padding:8px 14px;border-radius:6px;font-weight:700;cursor:pointer;",
            onclick: async () => {
              await api("/api/trading/emergency-stop/clear", { method: "POST", body: "{}" });
              renderTradingTerminal(container);
            },
          })
        : null;

      const feedSelect = el("select", { id: "aq-feed-select" }, [
        el("option", { value: "synthetic", text: "Synthetic Deterministic Fixture" }),
      ]);
      feedSelect.value = autoStatus.feed_source || "synthetic";

      const decisionSelect = el("select", { "aria-label": "Decision mode" }, [
        el("option", { value: "deterministic", text: "Deterministic S2" }),
        el("option", { value: "ai", text: "AI proposal (one attempt)" }),
      ]);
      decisionSelect.options[1].disabled = !aiStatus.attempt_available;
      const actionStatus = el("span", { role: "status" });
      const quoteStatus = el("span", { role: "status" });
      const quoteButton = el("button", {
        text: "Read Binance BTC/USDT",
        onclick: async () => {
          quoteStatus.textContent = "Reading public spot ticker…";
          try {
            const q = await api("/api/trading/market-quote/binance");
            quoteStatus.textContent = `${q.symbol} @ ${q.price} (${q.source}, ${q.timestamp_utc})`;
          } catch {
            quoteStatus.textContent = "Binance public ticker unavailable";
          }
        },
      });
      const barButton = el("button", {
        text: "Read Binance 1m Closed Bar",
        onclick: async () => {
          quoteStatus.textContent = "Reading latest closed spot bar…";
          try {
            const b = await api("/api/trading/market-bar/binance");
            quoteStatus.textContent = `${b.symbol} ${b.start_utc} · O ${b.open} H ${b.high} L ${b.low} C ${b.close} V ${b.volume}`;
          } catch {
            quoteStatus.textContent = "Binance closed bar unavailable";
          }
        },
      });
      const lastAI = aiStatus.last_ai_step;
      const autoBar = el("div", {
        style: "display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0;padding:12px;border:1px solid #334155;border-radius:8px;",
      }, [
        el("strong", { text: `Autonomous Runner (${autoStatus.state.toUpperCase()} | Ticks: ${autoStatus.ticks_processed}):` }),
        feedSelect,
        decisionSelect,
        el("button", {
          id: "aq-auto-start",
          text: "Start Runner",
          onclick: async (event) => {
            const button = event.currentTarget;
            button.disabled = true;
            actionStatus.textContent = "Running…";
            try {
              await api("/api/trading/autonomous/start", {
                method: "POST",
                body: JSON.stringify({
                  symbol: symInput.value || "XAU/USD",
                  strategy: "S2",
                  qty: qtyInput.value || "0.5",
                  feed_source: feedSelect.value,
                  decision_mode: decisionSelect.value,
                }),
              });
              renderTradingTerminal(container);
            } catch (error) {
              actionStatus.textContent = error.message;
            } finally {
              button.disabled = false;
            }
          },
        }),
        el("button", {
          id: "aq-auto-step",
          text: autoStatus.state === "stopped" ? "Deterministic Step" : "Refresh Runner",
          onclick: async () => {
            if (autoStatus.state === "stopped") {
              await api("/api/trading/autonomous/step", { method: "POST", body: "{}" });
            }
            renderTradingTerminal(container);
          },
        }),
        el("button", {
          id: "aq-auto-pause",
          text: "Pause",
          onclick: async () => {
            await api("/api/trading/autonomous/pause", { method: "POST", body: "{}" });
            renderTradingTerminal(container);
          },
        }),
        el("button", {
          id: "aq-auto-resume",
          text: "Resume",
          onclick: async () => {
            await api("/api/trading/autonomous/resume", { method: "POST", body: "{}" });
            renderTradingTerminal(container);
          },
        }),
        el("button", {
          id: "aq-auto-stop",
          text: "Stop Runner",
          onclick: async () => {
            await api("/api/trading/autonomous/stop", { method: "POST", body: "{}" });
            renderTradingTerminal(container);
          },
        }),
        actionStatus,
        el("span", {
          class: "badge",
          text: `AI Gateway: ${aiStatus.connected ? "Configured / Credential Ready" : "Unavailable"}${aiStatus.combo ? ` · ${aiStatus.combo}` : ""}${lastAI && !aiStatus.attempt_available ? " · attempt used" : ""}`,
          style: "padding:4px 8px;border-radius:4px;background:#0f172a;color:#94a3b8;",
        }),
        lastAI ? el("div", {
          style: "width:100%;",
          text: `Last AI: ${lastAI.decision} ${lastAI.symbol} @ ${lastAI.price} · ${lastAI.decision_source} · ${lastAI.model || "no model"} · Paper: ${lastAI.execution.status}${lastAI.execution.reason ? ` (${lastAI.execution.reason})` : ""}`,
        }) : null,
        autoStatus.last_decision
          ? el("div", {
              style: "width:100%;font-size:0.85rem;color:#cbd5e1;margin-top:4px;",
              text: `Last Decision: ${autoStatus.last_decision.decision} ${autoStatus.last_decision.symbol} @ ${autoStatus.last_decision.price} (${autoStatus.last_decision.source}) — ${autoStatus.last_decision.reason} [Execution: ${autoStatus.last_decision.execution ? autoStatus.last_decision.execution.status : "hold"}]`,
            })
          : null,
      ].filter(Boolean));

      const posRows = (summary.open_positions || []).map((p) =>
        el("tr", {}, [
          el("td", { text: p.symbol }),
          el("td", { text: p.side }),
          el("td", { text: p.qty }),
          el("td", { text: p.entry_price }),
          el("td", { text: p.current_price }),
          el("td", { text: p.unrealized_pnl || "0.00" }),
          el("td", {}, [
            el("button", {
              text: "Close Position",
              onclick: async () => {
                await api(`/api/trading/positions/${encodeURIComponent(p.position_id)}/close`, {
                  method: "POST", body: "{}",
                });
                renderTradingTerminal(container);
              },
            }),
          ]),
        ])
      );

      const posTable = el("table", { class: "data-table", style: "width:100%;margin:12px 0;" }, [
        el("thead", {}, [
          el("tr", {}, [
            el("th", { text: "Symbol" }),
            el("th", { text: "Side" }),
            el("th", { text: "Qty" }),
            el("th", { text: "Entry" }),
            el("th", { text: "Current" }),
            el("th", { text: "Unrealized PnL" }),
            el("th", { text: "Action" }),
          ]),
        ]),
        el("tbody", {}, posRows.length ? posRows : [el("tr", {}, [el("td", { colspan: "7", text: "No open positions" })])]),
      ]);

      container.innerHTML = "";
      container.appendChild(
        el("section", { style: "padding:16px;" }, [
          el("div", { style: "display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;" }, [
            el("h2", { text: "Trading Workstation" }),
            el("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap;" }, [
              modeBadge,
              modeSelect,
              resetBtn,
              clearStopBtn,
              stopBtn,
            ].filter(Boolean)),
          ]),
          statsGrid,
          autoBar,
          orderBar,
          el("h3", { text: "Open Positions" }),
          posTable,
          el("h3", { text: "Broker & Exchange Connectors" }),
          quoteButton,
          barButton,
          quoteStatus,
          connTable,
          el("h3", { text: "Recent Orders & Intents" }),
          orderTable,
        ])
      );
    } catch (err) {
      container.replaceChildren(el("p", { class: "message", text: `Trading Workstation error: ${err.message}` }));
    }
  }

  function injectNav() {
    const nav = document.getElementById("navigation");
    if (!nav || document.getElementById("nav-trading-workstation")) return;
    const btn = el("button", {
      id: "nav-trading-workstation",
      text: "Trading Workstation",
      type: "button",
      style: "margin-top:8px;font-weight:600;",
      onclick: () => {
        const bc = document.getElementById("breadcrumb");
        if (bc) bc.textContent = "Workspace / Trading Workstation";
        const content = document.getElementById("content");
        if (content) renderTradingTerminal(content);
      },
    });
    nav.appendChild(btn);
  }

  window.addEventListener("DOMContentLoaded", () => {
    setTimeout(injectNav, 150);
  });
})();
