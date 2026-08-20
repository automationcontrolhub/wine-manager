/**
 * Rilevamento del DISPOSITIVO, non della larghezza della finestra.
 *
 * La distinzione è voluta: la versione mobile deve comparire su iPhone, iPad e
 * Android, non su un browser desktop rimpicciolito. Una media query su width
 * farebbe l'opposto di quel che serve — un iPad in orizzontale è largo 1180px
 * (verrebbe trattato da desktop) mentre una finestra Chrome stretta su un PC
 * verrebbe trattata da telefono.
 *
 * Il valore non cambia mai durante la sessione, quindi si calcola una volta
 * sola: non serve né stato né listener di resize.
 */
export function isMobileDevice() {
  if (typeof navigator === 'undefined') return false;

  const ua = navigator.userAgent || '';

  // Android, sia telefoni che tablet.
  if (/Android/i.test(ua)) return true;

  // iPhone, iPod e iPad con user agent "classico" (iPadOS 12 e precedenti,
  // oppure iPad in modalità "Richiedi sito per dispositivi mobili").
  if (/iPhone|iPod|iPad/i.test(ua)) return true;

  // Da iPadOS 13 Safari si dichiara "Macintosh" ed è indistinguibile da un Mac
  // guardando il solo user agent. Il discriminante affidabile è il touch: un
  // Mac riporta maxTouchPoints 0, un iPad 5.
  if (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) return true;

  return false;
}
