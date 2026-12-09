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
      const [summary, connData] = await Promise.all([
        api("/api/trading/summary"),
        api("/api/trading/connectors"),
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
          await api("/api/trading/emergency-stop", { method: "POST" });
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
      const qtyInput = el("input", { value: "1.0", style: "padding:6px;width:80px;" });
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

      container.innerHTML = "";
      container.appendChild(
        el("section", { style: "padding:16px;" }, [
          el("div", { style: "display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;" }, [
            el("h2", { text: "Trading Workstation" }),
            el("div", { style: "display:flex;gap:8px;align-items:center;flex-wrap:wrap;" }, [
              modeBadge,
              modeSelect,
              resetBtn,
              stopBtn,
            ]),
          ]),
          statsGrid,
          orderBar,
          el("h3", { text: "Broker & Exchange Connectors" }),
          connTable,
          el("h3", { text: "Recent Orders & Intents" }),
          orderTable,
        ])
      );
    } catch (err) {
      container.innerHTML = `<p class='message'>Trading Workstation error: ${err.message}</p>`;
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
