import { useEffect, useRef, useState } from 'react'
import { AlertCircle, Camera, RefreshCw, RotateCcw, Upload, X, Check } from 'lucide-react'

interface Props {
  open: boolean
  title: string
  onClose: () => void
  onCapture: (file: File) => void
}

export default function CameraModal({ open, title, onClose, onCapture }: Props) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const fallbackInputRef = useRef<HTMLInputElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const [facingMode, setFacingMode] = useState<'environment' | 'user'>('environment')
  const [capturedUrl, setCapturedUrl] = useState<string | null>(null)
  const [capturedBlob, setCapturedBlob] = useState<Blob | null>(null)
  const [cameraError, setCameraError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)

  const stopStream = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
  }

  const startCamera = async (mode: 'environment' | 'user') => {
    stopStream()
    setCameraError(null)
    setStarting(true)

    if (!navigator.mediaDevices?.getUserMedia) {
      setStarting(false)
      setCameraError(
        'Live camera preview is not supported in this browser context. You can still use your device camera picker below.'
      )
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: mode },
          width: { ideal: 1280 },
          height: { ideal: 960 },
        },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play().catch(() => undefined)
      }
    } catch (err) {
      const message =
        err instanceof Error && err.name === 'NotAllowedError'
          ? 'Camera permission was denied. Allow camera access in your browser, or use the device camera picker below.'
          : 'No active webcam was detected or the camera is busy. You can use the device camera/file picker below.'
      setCameraError(message)
    } finally {
      setStarting(false)
    }
  }

  useEffect(() => {
    if (!open) {
      stopStream()
      if (capturedUrl) URL.revokeObjectURL(capturedUrl)
      setCapturedUrl(null)
      setCapturedBlob(null)
      setCameraError(null)
      return
    }
    startCamera(facingMode)
    return () => {
      stopStream()
    }
  }, [open, facingMode])

  if (!open) return null

  const handleTakePhoto = () => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas) return

    const width = video.videoWidth || 1280
    const height = video.videoHeight || 720
    canvas.width = width
    canvas.height = height
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    ctx.drawImage(video, 0, 0, width, height)
    canvas.toBlob(
      (blob) => {
        if (!blob) return
        if (capturedUrl) URL.revokeObjectURL(capturedUrl)
        setCapturedBlob(blob)
        setCapturedUrl(URL.createObjectURL(blob))
        stopStream()
      },
      'image/jpeg',
      0.92
    )
  }

  const handleRetake = () => {
    if (capturedUrl) URL.revokeObjectURL(capturedUrl)
    setCapturedUrl(null)
    setCapturedBlob(null)
    startCamera(facingMode)
  }

  const handleConfirm = () => {
    if (!capturedBlob) return
    const safeName = title.toLowerCase().includes('question')
      ? `question-photo-${Date.now()}.jpg`
      : `attempt-photo-${Date.now()}.jpg`
    const file = new File([capturedBlob], safeName, { type: 'image/jpeg' })
    onCapture(file)
    onClose()
  }

  const handleFallbackCapture = (file: File | undefined) => {
    if (!file) return
    onCapture(file)
    onClose()
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={`Click photo for ${title}`}
    >
      <div className="glass-card-elevated w-full max-w-xl overflow-hidden rounded-2xl border border-white/15 shadow-2xl">
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Camera className="h-4 w-4 text-sky-400" />
            <h3 className="text-sm font-semibold text-white">Click Photo — {title}</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close camera"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-5">
          {cameraError ? (
            <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 p-4 text-sm text-amber-100">
              <div className="flex items-start gap-2.5">
                <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
                <div>
                  <p className="font-semibold">Camera unavailable</p>
                  <p className="mt-1 text-xs leading-relaxed text-amber-200/90">
                    {cameraError}
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => startCamera(facingMode)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-semibold text-white hover:bg-white/15"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Retry Camera
                </button>
                <button
                  type="button"
                  onClick={() => fallbackInputRef.current?.click()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500"
                >
                  <Upload className="h-3.5 w-3.5" />
                  Open Device Camera / Picker
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="relative overflow-hidden rounded-xl border border-white/15 bg-black">
                {capturedUrl ? (
                  <img
                    src={capturedUrl}
                    alt="Captured preview"
                    className="max-h-80 w-full object-contain"
                  />
                ) : (
                  <video
                    ref={videoRef}
                    playsInline
                    muted
                    className="max-h-80 w-full object-contain"
                  />
                )}
                {starting && !capturedUrl && (
                  <div className="absolute inset-0 flex items-center justify-center bg-black/60 text-xs text-slate-300">
                    Starting camera...
                  </div>
                )}
              </div>

              <p className="text-center text-xs text-slate-400">
                Hold your notebook or question steady under bright light so every step is clear.
              </p>

              <div className="flex flex-wrap items-center justify-between gap-2">
                {!capturedUrl ? (
                  <>
                    <button
                      type="button"
                      onClick={() =>
                        setFacingMode((m) => (m === 'environment' ? 'user' : 'environment'))
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Switch Camera
                    </button>
                    <button
                      type="button"
                      disabled={starting}
                      onClick={handleTakePhoto}
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg hover:from-violet-500 hover:to-sky-500 disabled:opacity-50"
                    >
                      <Camera className="h-4 w-4" />
                      Capture Photo
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={handleRetake}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-white/10"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                      Retake
                    </button>
                    <button
                      type="button"
                      onClick={handleConfirm}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                    >
                      <Check className="h-4 w-4" />
                      Use This Photo
                    </button>
                  </>
                )}
              </div>
            </div>
          )}

          <canvas ref={canvasRef} className="hidden" />
          <input
            ref={fallbackInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            capture="environment"
            onChange={(e) => handleFallbackCapture(e.target.files?.[0])}
            className="hidden"
          />
        </div>
      </div>
    </div>
  )
}
