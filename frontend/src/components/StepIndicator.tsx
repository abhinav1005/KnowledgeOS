import type { StepItem } from '../types'

interface Props {
  steps: StepItem[]
}

export function StepIndicator({ steps }: Props) {
  if (steps.length === 0) return null

  return (
    <div className="flex flex-col gap-1 pl-5 mt-1">
      {steps.map((step) => (
        <div
          key={step.run_id}
          className={`flex items-center gap-2.5 px-2.5 py-1.5 rounded text-xs
            ${step.status === 'done' ? 'border-[0.5px] border-[#1a4731] bg-[#0d2818]' : ''}
            ${step.status === 'running' ? 'border-[0.5px] border-[#2d4a6e] bg-[#1f2937] animate-pulse' : ''}
            ${step.status === 'error' ? 'border-[0.5px] border-[#f85149]/30 bg-[#1a0d0d]' : ''}
          `}
        >
          {step.status === 'done' && (
            <span className="text-[var(--color-green)] text-sm">✓</span>
          )}
          {step.status === 'running' && (
            <span className="text-[var(--color-blue)] text-sm animate-spin inline-block">⟳</span>
          )}
          {step.status === 'error' && (
            <span className="text-[var(--color-red)] text-sm">✗</span>
          )}
          <span
            className={`
              ${step.status === 'done' ? 'text-[var(--color-green)]' : ''}
              ${step.status === 'running' ? 'text-[var(--color-primary)]' : ''}
              ${step.status === 'error' ? 'text-[var(--color-red)]' : ''}
            `}
          >
            {step.text}
          </span>
          {step.detail && (
            <span className="text-[var(--color-secondary)] ml-auto text-[11px]">
              {step.detail}
            </span>
          )}
        </div>
      ))}
    </div>
  )
}
