import { useState } from 'react'
import './App.css'

function App() {
  const [count, setCount] = useState(0)

  return (
    <main>
      <h1>Lingua Coach</h1>
      <p>Words practiced today: {count}</p>
      <button onClick={() => setCount(count + 1)}>
        I practiced a word
      </button>
    </main>
  )
}

export default App