import { useCallback, useRef, useState } from 'react';

/**
 * Handles camera/mic permission, live preview, and local video recording
 * for the interview session. Recording is captured client-side and made
 * available as a downloadable blob at the end of the session - wiring this
 * up to chunked cloud upload (S3/R2) is a backend/infra follow-up once a
 * `/interview/{id}/recording` upload endpoint exists.
 */
export function useCameraRecorder() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);

  const [status, setStatus] = useState('idle'); // idle | requesting | ready | denied | recording | stopped
  const [recordingUrl, setRecordingUrl] = useState(null);
  const [error, setError] = useState(null);

  const startCamera = useCallback(async () => {
    setStatus('requesting');
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setStatus('ready');
      return true;
    } catch (err) {
      setStatus('denied');
      setError(err?.message || 'Camera/microphone permission was denied.');
      return false;
    }
  }, []);

  const startRecording = useCallback(() => {
    if (!streamRef.current) return;
    chunksRef.current = [];
    try {
      const recorder = new MediaRecorder(streamRef.current, { mimeType: 'video/webm' });
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.start(1000);
      recorderRef.current = recorder;
      setStatus('recording');
    } catch {
      setError('Recording is not supported in this browser.');
    }
  }, []);

  const stopRecording = useCallback(() => {
    return new Promise((resolve) => {
      const recorder = recorderRef.current;
      if (!recorder || recorder.state === 'inactive') {
        resolve(null);
        return;
      }
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'video/webm' });
        const url = URL.createObjectURL(blob);
        setRecordingUrl(url);
        setStatus('stopped');
        resolve(url);
      };
      recorder.stop();
    });
  }, []);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  }, []);

  return { videoRef, status, error, recordingUrl, startCamera, startRecording, stopRecording, stopCamera };
}
