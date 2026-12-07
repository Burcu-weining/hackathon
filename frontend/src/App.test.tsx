import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import App from './App'

describe('Phase 1 demo app', () => {
  it('shows the home search entry point and demo banner', () => {
    render(<App />)
    expect(screen.getByText('What are you looking for?')).toBeInTheDocument()
    expect(screen.getByText(/Exploring sample memories/)).toBeInTheDocument()
  })

  it('navigates to search and filters demo memories', async () => {
    const user = userEvent.setup()
    render(<App />)
    await user.click(screen.getByRole('button', { name: /What are you looking for.*⌘ K/i }))
    const input = screen.getByRole('textbox', { name: 'Search memories' })
    await user.type(input, 'passport')
    expect(screen.getByText('Blue passport')).toBeInTheDocument()
    expect(screen.queryByText('Black leather wallet')).not.toBeInTheDocument()
  })

  it('runs the explicitly labelled demo scan flow', async () => {
    const user = userEvent.setup()
    render(<App />)
    await user.click(screen.getByRole('button', { name: /^Scan$/i }))
    expect(screen.getByText('Demo mode')).toBeInTheDocument()
    await user.upload(screen.getByLabelText('Upload space photo'), new File(['demo-image'], 'space.jpg', { type: 'image/jpeg' }))
    expect(await screen.findByText('We found 4 objects')).toBeInTheDocument()
    expect(screen.getByText(/sample data for demonstration/)).toBeInTheDocument()
  })
})
