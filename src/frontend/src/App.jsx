import { useCallback, useEffect, useRef, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import CompareSlider from './components/CompareSlider.jsx'

const API_BASE = import.meta.env.VITE_API_BASE || ''
const DAPI_WINDOW = [0.5, 99.5]

function percentileFromHistogram(histogram, count, percentile) {
  const target = Math.max(1, Math.round((percentile / 100) * count))
  let seen = 0
  for (let value = 0; value < histogram.length; value += 1) {
    seen += histogram[value]
    if (seen >= target) return value
  }
  return histogram.length - 1
}

async function makeDapiPreview(blob) {
  const bitmap = await createImageBitmap(blob)
  const canvas = document.createElement('canvas')
  canvas.width = bitmap.width
  canvas.height = bitmap.height
  const context = canvas.getContext('2d', { willReadFrequently: true })
  context.drawImage(bitmap, 0, 0)
  bitmap.close()

  const image = context.getImageData(0, 0, canvas.width, canvas.height)
  const histogram = new Uint32Array(256)
  let total = 0
  for (let i = 0; i < image.data.length; i += 4) {
    const value = image.data[i]
    histogram[value] += 1
    total += value
  }
  const count = image.data.length / 4
  const low = percentileFromHistogram(histogram, count, DAPI_WINDOW[0])
  const high = Math.max(low + 1, percentileFromHistogram(histogram, count, DAPI_WINDOW[1]))
  const scale = 255 / (high - low)
  for (let i = 0; i < image.data.length; i += 4) {
    const value = Math.round((image.data[i] - low) * scale)
    const display = Math.max(0, Math.min(255, value))
    image.data[i] = display
    image.data[i + 1] = display
    image.data[i + 2] = display
  }
  context.putImageData(image, 0, 0)
  const url = await new Promise((resolve, reject) => {
    canvas.toBlob((next) => (next ? resolve(URL.createObjectURL(next)) : reject(new Error('Preview failed'))), 'image/png')
  })
  return {
    url,
    stats: {
      mean: total / count,
      low,
      high,
      p99: percentileFromHistogram(histogram, count, 99),
    },
  }
}

export default function App() {
  const [file, setFile] = useState(null)
  const [direction, setDirection] = useState('he2dapi')
  const [originalUrl, setOriginalUrl] = useState(null)
  const [resultUrl, setResultUrl] = useState(null)
  const [rawResultUrl, setRawResultUrl] = useState(null)
  const [previewResultUrl, setPreviewResultUrl] = useState(null)
  const [resultStats, setResultStats] = useState(null)
  const [resultDirection, setResultDirection] = useState(null)
  const [resultMetadata, setResultMetadata] = useState(null)
  const [displayMode, setDisplayMode] = useState('window')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [health, setHealth] = useState(null)
  const urls = useRef([])
  const resultUrls = useRef([])

  const revokeResults = useCallback(() => {
    resultUrls.current.forEach((u) => URL.revokeObjectURL(u))
    resultUrls.current = []
  }, [])

  const revokeAll = useCallback(() => {
    urls.current.forEach((u) => URL.revokeObjectURL(u))
    urls.current = []
    revokeResults()
  }, [revokeResults])

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => (r.ok ? r.json() : null))
      .then(setHealth)
      .catch(() => setHealth(null))
    return revokeAll
  }, [revokeAll])

  const onDrop = useCallback(
    (accepted) => {
      const f = accepted[0]
      if (!f) return
      revokeAll()
      setFile(f)
      setResultUrl(null)
      setRawResultUrl(null)
      setPreviewResultUrl(null)
      setResultStats(null)
      setResultDirection(null)
    setResultMetadata(null)
      setResultMetadata(null)
      setError(null)
      const src = URL.createObjectURL(f)
      urls.current.push(src)
      setOriginalUrl(src)
    },
    [revokeAll],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    maxSize: 64 * 1024 * 1024,
    accept: {
      'image/png': ['.png'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/tiff': ['.tif', '.tiff'],
    },
  })

  const translate = async () => {
    if (!file || loading) return
    setLoading(true)
    setError(null)
    revokeResults()
    setResultUrl(null)
    setRawResultUrl(null)
    setPreviewResultUrl(null)
    setResultStats(null)
    setResultDirection(null)
    setResultMetadata(null)
    const endpoint = '/translate'
    const body = new FormData()
    body.append('file', file)
    try {
      const res = await fetch(`${API_BASE}${endpoint}?direction=${encodeURIComponent(direction)}`, {
        method: 'POST',
        body,
      })
      if (!res.ok) {
        let detail = `${res.status} ${res.statusText}`
        try {
          const payload = await res.json()
          detail = typeof payload.detail === 'string'
            ? payload.detail
            : payload.detail?.message || payload.detail?.code || detail
        } catch {
          /* non-JSON error */
        }
        throw new Error(detail)
      }
      const responseDirection = res.headers.get('X-Direction')
      const metadata = {
        direction: responseDirection,
        modelId: res.headers.get('X-Model-Id'),
        modelSha256: res.headers.get('X-Model-SHA256'),
        inputSha256: res.headers.get('X-Input-SHA256'),
        outputSha256: res.headers.get('X-Output-SHA256'),
        generatedUtc: res.headers.get('X-Generated-UTC'),
      }
      if (Object.values(metadata).some((value) => !value)) {
        throw new Error('Response is missing required output provenance headers')
      }
      const blob = await res.blob()
      const raw = URL.createObjectURL(blob)
      resultUrls.current.push(raw)
      setRawResultUrl(raw)
      setResultUrl(raw)
      setResultDirection(responseDirection)
      setResultMetadata(metadata)
      setDisplayMode('window')
      if (responseDirection === 'he2dapi') {
        try {
          const preview = await makeDapiPreview(blob)
          resultUrls.current.push(preview.url)
          setPreviewResultUrl(preview.url)
          setResultUrl(preview.url)
          setResultStats(preview.stats)
        } catch {
          setPreviewResultUrl(null)
        }
      }
    } catch (e) {
      setError(e.message || 'Translation failed')
    } finally {
      setLoading(false)
    }
  }

  const reset = () => {
    revokeAll()
    setFile(null)
    setOriginalUrl(null)
    setResultUrl(null)
    setRawResultUrl(null)
    setPreviewResultUrl(null)
    setResultStats(null)
    setResultDirection(null)
    setResultMetadata(null)
    setError(null)
  }

  const isDapiResult = resultDirection === 'he2dapi'
  const visibleResultUrl = isDapiResult && displayMode === 'raw' ? rawResultUrl : resultUrl
  const downloadUrl = rawResultUrl || resultUrl

  return (
    <div className="app">
      <header>
        <div className="brand">
          <span className="dot" />
          <h1>H&amp;E / DAPI Virtual Staining</h1>
        </div>
        <span className="badge">research demo · not for diagnosis</span>
      </header>

      <main>
        <section className="panel">
          <div className="controls">
            <div className="segmented" role="group" aria-label="Translation direction">
              <button
                className={direction === 'he2dapi' ? 'active' : ''}
                onClick={() => setDirection('he2dapi')}
              >
                H&amp;E → DAPI
              </button>
              <button
                className={direction === 'dapi2he' ? 'active' : ''}
                onClick={() => setDirection('dapi2he')}
              >
                DAPI → H&amp;E-like
              </button>
            </div>
            <span className="hint">
              patch only: PNG/JPG/TIFF · max 64 MB / 16 MP · whole-slide inference unavailable
            </span>
          </div>

          <div
            {...getRootProps()}
            className={`dropzone${isDragActive ? ' drag' : ''}${file ? ' has-file' : ''}`}
          >
            <input {...getInputProps()} />
            {file ? (
              <div className="file-info">
                <strong>{file.name}</strong>
                <span>{(file.size / 1024 / 1024).toFixed(1)} MB</span>
              </div>
            ) : (
              <div className="file-info">
                <strong>Drop an image here</strong>
                <span>or click to choose a file</span>
              </div>
            )}
          </div>

          <div className="actions">
            <button className="primary" onClick={translate} disabled={!file || loading}>
              {loading ? 'Translating…' : 'Translate'}
            </button>
            <button onClick={reset} disabled={!file || loading}>
              Clear
            </button>
            {resultUrl && (
              <a className="button" href={downloadUrl} download={`synthetic_${resultDirection}.png`}>
                Download watermarked PNG + provenance
              </a>
            )}
          </div>

          {error && <p className="error">{error}</p>}
        </section>

        {resultUrl && (
          <section className="panel result">
            <div className="result-head">
              <h2>Result</h2>
              <div className="result-tools">
                {isDapiResult && previewResultUrl && (
                  <div className="segmented compact" role="group" aria-label="DAPI display window">
                    <button
                      className={displayMode === 'window' ? 'active' : ''}
                      onClick={() => {
                        setDisplayMode('window')
                        setResultUrl(previewResultUrl)
                      }}
                    >
                      Auto window
                    </button>
                    <button
                      className={displayMode === 'raw' ? 'active' : ''}
                      onClick={() => {
                        setDisplayMode('raw')
                        setResultUrl(rawResultUrl)
                      }}
                    >
                      Original
                    </button>
                  </div>
                )}
                <span className="badge warn">SYNTHETIC</span>
              </div>
            </div>
            <CompareSlider before={originalUrl} after={visibleResultUrl} />
            {isDapiResult && resultStats && (
              <p className="hint">
                DAPI mean {resultStats.mean.toFixed(1)}/255, p99 {resultStats.p99}/255. Preview uses
                a {resultStats.low}–{resultStats.high} percentile window; download preserves the
                watermarked PNG and embedded provenance.
              </p>
            )}
            <p className="disclaimer">
              Predicted {resultDirection === 'he2dapi' ? 'DAPI' : 'H&amp;E-like visualization'} is
              synthetic and must not be used for clinical diagnosis.
            </p>
            {resultMetadata && (
              <p className="hint provenance">
                Actual direction: <code>{resultMetadata.direction}</code>
                <br />
                Model: <code>{resultMetadata.modelId}</code>
                <br />
                Model SHA-256: <code>{resultMetadata.modelSha256}</code>
                <br />
                Generated UTC: <code>{resultMetadata.generatedUtc}</code>
              </p>
            )}
          </section>
        )}

        <section className="panel status">
          <h2>System</h2>
          <p>
            {health
              ? `backend ${health.status} · ${Object.entries(health.models || {})
                  .map(([name, model]) => `${name}:${model.ready ? 'ready' : 'unavailable'}`)
                  .join(' · ')}`
              : 'backend offline (start it with `uvicorn src.backend.main:app --port 8000`)'}
          </p>
        </section>
      </main>

      <footer>H&amp;E ↔ DAPI · research patch inference · not for diagnosis</footer>
    </div>
  )
}
