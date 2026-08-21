import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Text-to-speech for the AI interviewer's questions, using the browser's
 * built-in SpeechSynthesis API (no external API key or cost).
 */
export function useTextToSpeech() {
  const [speaking, setSpeaking] = useState(false);
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  const speak = useCallback((text, gender = 'girl') => {
    if (!supported) return Promise.resolve();

    return new Promise((resolve) => {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'en-IN';
      utterance.rate = 0.98;
      utterance.pitch = gender === 'girl' ? 1.08 : 0.92;

      const voices = window.speechSynthesis.getVoices();
      const preferred =
        voices.find((v) => v.lang === 'en-IN') ||
        voices.find((v) => v.lang?.startsWith('en') && (gender === 'girl' ? /female/i.test(v.name) : /male/i.test(v.name))) ||
        voices.find((v) => v.lang?.startsWith('en'));
      if (preferred) utterance.voice = preferred;

      utterance.onstart = () => setSpeaking(true);
      utterance.onend = () => {
        setSpeaking(false);
        resolve();
      };
      utterance.onerror = () => {
        setSpeaking(false);
        resolve();
      };

      window.speechSynthesis.speak(utterance);
    });
  }, [supported]);

  const stop = useCallback(() => {
    if (supported) window.speechSynthesis.cancel();
    setSpeaking(false);
  }, [supported]);

  return { speak, stop, speaking, supported };
}

/**
 * Speech-to-text for the candidate's spoken answers, using the browser's
 * SpeechRecognition API (webkit-prefixed in Chrome). Falls back gracefully
 * (supported: false) in browsers without it - the UI should offer a text
 * fallback in that case.
 */
export function useSpeechRecognition() {
  const RecognitionClass =
    typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
  const supported = !!RecognitionClass;

  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const recognitionRef = useRef(null);
  const finalTranscriptRef = useRef('');

  useEffect(() => {
    if (!supported) return;
    const recognition = new RecognitionClass();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-IN';

    recognition.onresult = (event) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const chunk = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscriptRef.current += chunk + ' ';
        } else {
          interim += chunk;
        }
      }
      setTranscript((finalTranscriptRef.current + interim).trim());
    };

    recognition.onerror = () => {
      // Common cause: mic permission denied or brief network hiccup - just stop listening state.
      setListening(false);
    };

    recognition.onend = () => {
      setListening(false);
    };

    recognitionRef.current = recognition;
    return () => {
      recognition.stop();
    };
  }, [supported, RecognitionClass]);

  const start = useCallback(() => {
    if (!supported || !recognitionRef.current) return;
    finalTranscriptRef.current = '';
    setTranscript('');
    try {
      recognitionRef.current.start();
      setListening(true);
    } catch {
      // already started - ignore
    }
  }, [supported]);

  const stop = useCallback(() => {
    if (!supported || !recognitionRef.current) return;
    recognitionRef.current.stop();
    setListening(false);
  }, [supported]);

  const reset = useCallback(() => {
    finalTranscriptRef.current = '';
    setTranscript('');
  }, []);

  return { start, stop, reset, listening, transcript, supported };
}
