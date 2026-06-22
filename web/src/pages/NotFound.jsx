import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="container-x py-24 text-center">
      <div className="h-display text-8xl gradient-text mb-4">404</div>
      <h1 className="text-2xl font-semibold mb-2">That page doesn't exist.</h1>
      <p className="text-muted mb-6">But the right one is probably right here.</p>
      <Link to="/" className="btn-primary inline-flex">Go home</Link>
    </div>
  )
}
