import { cn } from '@/lib/utils'
export const Card = ({ className, ...p }) => <div className={cn('rounded-2xl border border-indigo-700 bg-indigo-900/50 p-4 backdrop-blur', className)} {...p} />
