import { useEffect, useRef, useState } from 'react'

// Browsers record in different formats: Chrome and Firefox use WebM, Safari uses MP4.
const FORMATS = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus']

export type RecorderStatus = 'idle' | 'recording' | 'unsupported' | 'denied'

export type Recording = {
  blob: Blob
  filename: string // the extension tells the transcription service the format
}

function pickFormat(): string | null {
  if (typeof MediaRecorder === 'undefined' || !navigator.mediaDevices?.getUserMedia) return null
  return FORMATS.find((f) => MediaRecorder.isTypeSupported(f)) ?? null
}

function extensionFor(format: string) {
  if (format.includes('mp4')) return 'mp4'
  if (format.includes('ogg')) return 'ogg'
  return 'webm'
}

// A custom hook: wraps the browser's MediaRecorder so a component can just call
// start() and stop(), and read the status.
export function useRecorder() {
  const [format] = useState(pickFormat)
  const [status, setStatus] = useState<RecorderStatus>(format ? 'idle' : 'unsupported')
  const recorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const chunksRef = useRef<Blob[]>([])

  function releaseMicrophone() {
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
  }

  // If the component disappears mid-recording, switch the microphone off.
  useEffect(() => releaseMicrophone, [])

  async function start() {
    if (!format || status === 'recording') return
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
      chunksRef.current = []
      const recorder = new MediaRecorder(stream, { mimeType: format })
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data)
      }
      recorder.start()
      recorderRef.current = recorder
      setStatus('recording')
    } catch {
      releaseMicrophone()
      setStatus('denied') // the person said no, or there's no microphone
    }
  }

  // Stops recording and gives back the audio (or null if nothing was recorded).
  function stop(): Promise<Recording | null> {
    const recorder = recorderRef.current
    if (!recorder || recorder.state === 'inactive' || !format) return Promise.resolve(null)
    return new Promise((resolve) => {
      recorder.onstop = () => {
        releaseMicrophone()
        recorderRef.current = null
        setStatus('idle')
        const blob = new Blob(chunksRef.current, { type: format.split(';')[0] })
        resolve(blob.size > 0 ? { blob, filename: `speech.${extensionFor(format)}` } : null)
      }
      recorder.stop()
    })
  }

  return { status, start, stop }
}
