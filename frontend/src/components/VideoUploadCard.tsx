import { type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Film, Upload } from 'lucide-react'
import { uploadVideo } from '../lib/api'

const PROCEDURE_OPTIONS = [
  { value: 'laparoscopic_cholecystectomy', label: 'Laparoscopic Cholecystectomy' },
  { value: 'laparoscopic_appendectomy', label: 'Laparoscopic Appendectomy' },
  { value: 'laparoscopic_simulation', label: 'Laparoscopic Simulation Training' },
  { value: 'general_surgical_education', label: 'General Surgical Education' },
]

export function VideoUploadCard({
  onUploaded,
}: {
  onUploaded?: (videoId: string) => void
}) {
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [procedureType, setProcedureType] = useState('laparoscopic_cholecystectomy')
  const [description, setDescription] = useState('')
  const [progress, setProgress] = useState<number>(0)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error('Please select an MP4 or MOV file.')
      return uploadVideo(
        { file, title, procedureType, description },
        (pct) => setProgress(pct),
      )
    },
    onSuccess: (created) => {
      setFile(null)
      setTitle('')
      setDescription('')
      setProgress(0)
      setErrorMessage(null)
      void queryClient.invalidateQueries({ queryKey: ['videos'] })
      onUploaded?.(created.id)
    },
    onError: (err: unknown) => {
      setProgress(0)
      const msg =
        err instanceof Error
          ? err.message
          : 'Upload failed. Please verify the file is MP4 or MOV.'
      setErrorMessage(msg)
    },
  })

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    setErrorMessage(null)
    if (!file) {
      setErrorMessage('Select an MP4 or MOV surgical video first.')
      return
    }
    mutation.mutate()
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-800 bg-slate-900 p-5 shadow-sm"
    >
      <div className="mb-4 flex items-center gap-2.5">
        <div className="rounded-lg bg-cyan-500/10 p-2 text-cyan-400">
          <Upload className="h-5 w-5" />
        </div>
        <div>
          <h2 className="text-base font-semibold text-white">Upload Surgical Lesson</h2>
          <p className="text-xs text-slate-400">
            Supports local MP4 and MOV procedure or simulator recordings
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="md:col-span-2">
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Video File (.mp4, .mov)
          </label>
          <label className="flex cursor-pointer items-center justify-between rounded-lg border border-dashed border-slate-700 bg-slate-950/60 px-4 py-3 text-sm text-slate-300 transition hover:border-cyan-500/60">
            <span className="flex items-center gap-2 truncate">
              <Film className="h-4 w-4 shrink-0 text-cyan-400" />
              {file ? file.name : 'Choose MP4 or MOV video file...'}
            </span>
            <span className="ml-3 rounded bg-slate-800 px-2.5 py-1 text-xs text-slate-200">
              Browse
            </span>
            <input
              type="file"
              accept=".mp4,.mov,video/mp4,video/quicktime"
              className="hidden"
              onChange={(e) => {
                const selected = e.target.files?.[0] ?? null
                setFile(selected)
                if (selected && !title) {
                  setTitle(selected.name.replace(/\.[^/.]+$/, ''))
                }
              }}
            />
          </label>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Lesson Title
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Laparoscopic Cholecystectomy — Case 01"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Procedure Category
          </label>
          <select
            value={procedureType}
            onChange={(e) => setProcedureType(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
          >
            {PROCEDURE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="md:col-span-2">
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Educational Notes (Optional)
          </label>
          <textarea
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Learning objectives or simulation context..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>
      </div>

      {mutation.isPending && (
        <div className="mt-4 space-y-1">
          <div className="flex justify-between text-xs text-slate-300">
            <span>Uploading to local lesson storage...</span>
            <span>{progress}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full bg-cyan-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {errorMessage && (
        <p className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {errorMessage}
        </p>
      )}

      <div className="mt-4 flex justify-end">
        <button
          type="submit"
          disabled={mutation.isPending || !file}
          className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Upload className="h-4 w-4" />
          {mutation.isPending ? 'Uploading...' : 'Upload Lesson'}
        </button>
      </div>
    </form>
  )
}
