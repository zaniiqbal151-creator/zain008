import { useCallback, useEffect, useState } from "react"
import { api } from "./api/client"
import ApplianceList from "./components/ApplianceList"
import LiveGauge from "./components/LiveGauge"
import LoadSheddingBanner from "./components/LoadSheddingBanner"
import Panel from "./components/Panel"
import PredictedBillCard from "./components/PredictedBillCard"
import UsageTrendChart from "./components/UsageTrendChart"
import { usePolling } from "./hooks/usePolling"

const LIVE_POLL_MS = 3000
const HISTORY_POLL_MS = 15000
const PREDICTION_POLL_MS = 30000
const LOADSHED_POLL_MS = 5000

export default function App() {
  const [targetKw, setTargetKw] = useState(3.0)
  const [appliances, setAppliances] = useState([])
  const [applianceError, setApplianceError] = useState(null)

  const refreshAppliances = useCallback(async () => {
    try {
      const data = await api.getAppliances()
      setAppliances(data)
      setApplianceError(null)
    } catch (err) {
      setApplianceError(err)
    }
  }, [])

  useEffect(() => {
    refreshAppliances()
    const id = setInterval(refreshAppliances, 10000)
    return () => clearInterval(id)
  }, [refreshAppliances])

  const { data: live } = usePolling(() => api.getLiveReadings(), LIVE_POLL_MS)
  const { data: history } = usePolling(() => api.getHistory("hourly", 24), HISTORY_POLL_MS)
  const { data: prediction, error: predictionError } = usePolling(
    () => api.getPredictedBill(),
    PREDICTION_POLL_MS,
  )
  const { data: recommendation } = usePolling(
    () => api.getLoadSheddingRecommendation(targetKw),
    LOADSHED_POLL_MS,
    [targetKw],
  )

  const currentKw = live?.current_kw ?? 0
  const latestTs = live?.latest?.timestamp ? new Date(live.latest.timestamp).getTime() : null
  const connected = latestTs ? Date.now() - latestTs < LIVE_POLL_MS * 4 : false

  async function handleToggle(id) {
    setAppliances((prev) => prev.map((a) => (a.id === id ? { ...a, is_on: !a.is_on } : a)))
    try {
      await api.toggleAppliance(id)
    } finally {
      refreshAppliances()
    }
  }

  async function handleDelete(id) {
    setAppliances((prev) => prev.filter((a) => a.id !== id))
    try {
      await api.deleteAppliance(id)
    } finally {
      refreshAppliances()
    }
  }

  async function handleAdd(data) {
    await api.createAppliance(data)
    await refreshAppliances()
  }

  return (
    <div className="min-h-screen bg-[var(--color-bg)] px-4 py-6 md:px-8">
      <header className="mx-auto mb-6 flex max-w-7xl items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[var(--color-text)]">
            SMART <span className="text-[var(--color-accent)]">METER</span>
          </h1>
          <p className="text-xs text-[var(--color-text-faint)]">
            Load prediction &amp; load-shedding advisor
          </p>
        </div>
        <div className="text-right font-mono text-xs text-[var(--color-text-dim)]">
          <div>{live?.latest ? `${live.latest.voltage.toFixed(1)} V` : "— V"}</div>
          <div>{live?.latest ? `${live.latest.current.toFixed(2)} A` : "— A"}</div>
        </div>
      </header>

      <main className="mx-auto flex max-w-7xl flex-col gap-4">
        <LoadSheddingBanner recommendation={recommendation} targetKw={targetKw} onTargetChange={setTargetKw} />

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="flex flex-col gap-4 lg:col-span-8">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Panel title="Live Load">
                <LiveGauge currentKw={currentKw} targetKw={targetKw} connected={connected} />
              </Panel>
              <Panel title="Predicted Monthly Bill">
                <PredictedBillCard prediction={prediction} error={predictionError} />
              </Panel>
            </div>

            <Panel title="Usage — last 24 hours">
              <UsageTrendChart buckets={history?.buckets ?? []} />
            </Panel>
          </div>

          <div className="lg:col-span-4">
            <Panel title="Appliances" subtitle={applianceError ? "Failed to load appliances" : undefined}>
              <ApplianceList
                appliances={appliances}
                onToggle={handleToggle}
                onDelete={handleDelete}
                onAdd={handleAdd}
              />
            </Panel>
          </div>
        </div>
      </main>
    </div>
  )
}
