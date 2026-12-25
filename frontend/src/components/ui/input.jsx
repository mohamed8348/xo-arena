import { cn } from '@/lib/utils'
export const Input = ({ className, ...p }) => <input className={cn('w-full rounded-lg border border-indigo-400 bg-indigo-950 p-2', className)} {...p} />
