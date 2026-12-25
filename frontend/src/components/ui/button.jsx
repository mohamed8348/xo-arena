import { Slot } from '@radix-ui/react-slot'
import { cva } from 'class-variance-authority'
import { cn } from '@/lib/utils'
const variants = cva('inline-flex items-center justify-center rounded-lg px-4 py-2 font-semibold disabled:opacity-40', {
  variants: { variant: { default: 'bg-amber-300 text-indigo-950', link: 'underline' } }, defaultVariants: { variant: 'default' } })
export function Button({ className, variant, asChild, ...props }) {
  const C = asChild ? Slot : 'button'
  return <C className={cn(variants({ variant }), className)} {...props} />
}
