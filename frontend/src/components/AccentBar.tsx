import { useState } from 'react'
import './AccentBar.css'

// The letters each language needs that an English keyboard doesn't have.
const ACCENTS: Record<string, string[]> = {
  French: ['é', 'è', 'ê', 'ë', 'à', 'â', 'î', 'ï', 'ô', 'ù', 'û', 'ü', 'ç', 'œ', 'æ', '«', '»'],
  Spanish: ['á', 'é', 'í', 'ó', 'ú', 'ü', 'ñ', '¿', '¡'],
  German: ['ä', 'ö', 'ü', 'ß'],
  Italian: ['à', 'è', 'é', 'ì', 'ò', 'ù'],
}

type AccentBarProps = {
  language: string
  onInsert: (text: string) => void
  disabled?: boolean
}

function AccentBar({ language, onInsert, disabled }: AccentBarProps) {
  const [capitals, setCapitals] = useState(false)
  const letters = ACCENTS[language]
  if (!letters) return null // English needs no extra letters

  // ß and the punctuation marks have no capital form we want here.
  const show = (letter: string) =>
    capitals && letter !== 'ß' ? letter.toUpperCase() : letter

  return (
    <div className="accent-bar" role="group" aria-label={`${language} letters`}>
      <button
        type="button"
        className={capitals ? 'key shift on' : 'key shift'}
        aria-pressed={capitals}
        title="Capital letters"
        disabled={disabled}
        // onMouseDown + preventDefault keeps the cursor in the text box.
        onMouseDown={(e) => e.preventDefault()}
        onClick={() => setCapitals(!capitals)}
      >
        ⇧
      </button>
      {letters.map((letter) => (
        <button
          key={letter}
          type="button"
          className="key"
          disabled={disabled}
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => onInsert(show(letter))}
        >
          {show(letter)}
        </button>
      ))}
    </div>
  )
}

export default AccentBar
