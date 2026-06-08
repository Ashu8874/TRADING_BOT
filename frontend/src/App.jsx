import { useMemo, useState } from 'react'

const ORDER_TYPES = ['MARKET', 'LIMIT', 'STOP_MARKET', 'STOP_LIMIT']
const SIDES = ['BUY', 'SELL']
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const initialForm = {
  symbol: 'BTCUSDT',
  side: 'BUY',
  order_type: 'MARKET',
  quantity: '0.01',
  price: '',
  stop_price: '',
}

function requiresPrice(orderType) {
  return orderType === 'LIMIT' || orderType === 'STOP_MARKET' || orderType === 'STOP_LIMIT'
}

function requiresStopPrice(orderType) {
  return orderType === 'STOP_LIMIT'
}

export default function App() {
  const [form, setForm] = useState(initialForm)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('Ready.')
  const [result, setResult] = useState(null)

  const showPrice = useMemo(() => requiresPrice(form.order_type), [form.order_type])
  const showStopPrice = useMemo(() => requiresStopPrice(form.order_type), [form.order_type])

  function update(field, value) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }))
  }

  async function submitOrder(event) {
    event.preventDefault()
    setLoading(true)
    setMessage('Sending order...')
    setResult(null)

    const payload = {
      symbol: form.symbol.trim().toUpperCase(),
      side: form.side,
      order_type: form.order_type,
      quantity: form.quantity,
      price: showPrice ? form.price : null,
      stop_price: showStopPrice ? form.stop_price : null,
    }

    try {
      const response = await fetch(`${API_URL}/api/order`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Order request failed')
      }

      setMessage(`Order placed successfully. orderId=${data.order.orderId}`)
      setResult(data.order)
    } catch (error) {
      setMessage(error.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page">
      <section className="shell">
        <div className="hero">
          <p className="eyebrow">Trading Bot</p>
          <h1>React UI for Binance Futures Testnet</h1>
          <p className="lead">
            A small browser-based form that talks to the local Python API and reuses the
            same order logic as the CLI.
          </p>
        </div>

        <form className="card" onSubmit={submitOrder}>
          <div className="grid">
            <label>
              <span>Symbol</span>
              <input
                value={form.symbol}
                onChange={(e) => update('symbol', e.target.value)}
                placeholder="BTCUSDT"
              />
            </label>

            <label>
              <span>Side</span>
              <select value={form.side} onChange={(e) => update('side', e.target.value)}>
                {SIDES.map((side) => (
                  <option key={side} value={side}>
                    {side}
                  </option>
                ))}
              </select>
            </label>

            <label>
              <span>Order type</span>
              <select
                value={form.order_type}
                onChange={(e) =>
                  update(
                    'order_type',
                    e.target.value,
                  )
                }
              >
                {ORDER_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
            </label>

            <label>
              <span>Quantity</span>
              <input
                value={form.quantity}
                onChange={(e) => update('quantity', e.target.value)}
                placeholder="0.01"
              />
            </label>

            {showPrice ? (
              <label>
                <span>Price</span>
                <input
                  value={form.price}
                  onChange={(e) => update('price', e.target.value)}
                  placeholder="110000"
                />
              </label>
            ) : null}

            {showStopPrice ? (
              <label>
                <span>Stop price</span>
                <input
                  value={form.stop_price}
                  onChange={(e) => update('stop_price', e.target.value)}
                  placeholder="80000"
                />
              </label>
            ) : null}
          </div>

          <button type="submit" disabled={loading}>
            {loading ? 'Placing order...' : 'Place order'}
          </button>
        </form>

        <section className="status card">
          <div className="status-line">
            <span>Status</span>
            <strong>{message}</strong>
          </div>

          {result ? (
            <pre className="result">{JSON.stringify(result, null, 2)}</pre>
          ) : (
            <p className="hint">Order response will appear here.</p>
          )}
        </section>
      </section>
    </main>
  )
}
