import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { AnimatePresence, motion } from 'framer-motion'
import Markdown from 'react-markdown'
import { Bot, Loader2, MessageCircle, SendHorizontal, Sparkles, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/api/client'
import { useChat } from '@/api/hooks'
import { useAuth } from '@/stores/auth'
import { cn } from '@/lib/utils'

interface Message {
  role: 'user' | 'assistant'
  content: string
  tools?: string[]
}

const SUGGESTIONS = [
  'কাল সন্ধ্যায় ফুটসাল কোর্ট ফাঁকা আছে?',
  'How much advance do I have to pay?',
  'বুকিং বাতিল করলে টাকা ফেরত পাব?',
]

// friendly names for the tools the server reports in tools_used
const TOOL_LABEL: Record<string, string> = {
  find_courts: 'Looked up courts',
  free_slots: 'Checked free slots',
  price_quote: 'Calculated a price',
  booking_status: 'Checked your bookings',
  search_knowledge: 'Searched venue rules',
  daily_revenue: 'Read the daily report',
}

const MAX_HISTORY = 20 // the server accepts at most 20 earlier messages

export function ChatWidget() {
  const token = useAuth((state) => state.token)
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const chat = useChat()
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, chat.isPending, open])

  // a different user must not see the previous conversation
  useEffect(() => {
    if (!token) setMessages([])
  }, [token])

  function send(text: string) {
    const message = text.trim()
    if (!message || chat.isPending) return
    const history = messages.slice(-MAX_HISTORY).map(({ role, content }) => ({ role, content }))
    setMessages((current) => [...current, { role: 'user', content: message }])
    setInput('')
    chat.mutate(
      { message, history },
      {
        onSuccess: (reply) =>
          setMessages((current) => [...current, { role: 'assistant', content: reply.answer, tools: reply.tools_used }]),
        onError: (error) => {
          const text =
            error instanceof ApiError && error.status === 429
              ? 'You are sending messages too fast. Please wait a moment.'
              : error instanceof ApiError
                ? error.message
                : 'The assistant is not available right now.'
          setMessages((current) => [...current, { role: 'assistant', content: text }])
        },
      },
    )
  }

  return (
    <>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.96 }}
            transition={{ duration: 0.2 }}
            className="glass fixed right-4 bottom-24 z-50 flex h-[min(34rem,calc(100svh-8rem))] w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-3xl shadow-2xl sm:right-6 sm:w-[24rem]"
          >
            <div className="flex items-center justify-between border-b bg-primary/10 px-5 py-4">
              <div className="flex items-center gap-3">
                <div className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground">
                  <Sparkles className="size-4.5" />
                </div>
                <div>
                  <p className="font-display font-semibold">FUTSORA Assistant</p>
                  <p className="text-xs text-muted-foreground">বাংলা ও English</p>
                </div>
              </div>
              <Button variant="ghost" size="icon" onClick={() => setOpen(false)} aria-label="Close chat">
                <X className="size-4" />
              </Button>
            </div>

            {!token ? (
              <div className="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-center">
                <Bot className="size-10 text-muted-foreground" strokeWidth={1.4} />
                <p className="font-medium">Sign in to chat</p>
                <p className="text-sm text-muted-foreground">Ask about free slots, prices, refunds and venue rules.</p>
                <Button render={<Link to="/login" onClick={() => setOpen(false)} />}>Sign in</Button>
              </div>
            ) : (
              <>
                <div className="flex-1 space-y-3 overflow-y-auto p-4">
                  {messages.length === 0 && (
                    <div className="space-y-2">
                      <p className="text-sm text-muted-foreground">Hi! Ask me anything, for example:</p>
                      {SUGGESTIONS.map((item) => (
                        <button
                          key={item}
                          onClick={() => send(item)}
                          className="block w-full rounded-xl border bg-card/60 px-3.5 py-2.5 text-left text-sm transition-colors hover:border-primary/50"
                        >
                          {item}
                        </button>
                      ))}
                    </div>
                  )}
                  {messages.map((message, index) => (
                    <div key={index} className={cn('flex', message.role === 'user' ? 'justify-end' : 'justify-start')}>
                      <div
                        className={cn(
                          'max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm',
                          message.role === 'user' ? 'rounded-br-md bg-primary text-primary-foreground' : 'rounded-bl-md bg-muted',
                        )}
                      >
                        {message.role === 'assistant' ? (
                          <div className="space-y-2 [&_li]:ml-4 [&_ol]:list-decimal [&_p]:leading-relaxed [&_strong]:font-semibold [&_ul]:list-disc">
                            <Markdown>{message.content}</Markdown>
                          </div>
                        ) : (
                          message.content
                        )}
                        {message.tools && message.tools.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1.5 border-t border-foreground/10 pt-2">
                            {[...new Set(message.tools)].map((tool) => (
                              <span key={tool} className="rounded-full bg-background/60 px-2 py-0.5 text-[10px] text-muted-foreground">
                                {TOOL_LABEL[tool] ?? tool}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                  {chat.isPending && (
                    <div className="flex justify-start">
                      <div className="flex items-center gap-2 rounded-2xl rounded-bl-md bg-muted px-3.5 py-2.5 text-sm text-muted-foreground">
                        <Loader2 className="size-3.5 animate-spin" /> Thinking…
                      </div>
                    </div>
                  )}
                  <div ref={endRef} />
                </div>

                <form
                  onSubmit={(event) => { event.preventDefault(); send(input) }}
                  className="flex items-center gap-2 border-t p-3"
                >
                  <input
                    value={input}
                    onChange={(event) => setInput(event.target.value)}
                    maxLength={1000}
                    placeholder="Type your question…"
                    className="h-10 flex-1 rounded-xl border bg-background px-3.5 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/40"
                  />
                  <Button type="submit" size="icon" className="size-10" disabled={!input.trim() || chat.isPending} aria-label="Send">
                    <SendHorizontal className="size-4" />
                  </Button>
                </form>
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      <button
        onClick={() => setOpen((value) => !value)}
        className="fixed right-4 bottom-5 z-50 grid size-14 place-items-center rounded-full bg-primary text-primary-foreground shadow-xl shadow-primary/30 transition-transform hover:scale-105 sm:right-6"
        aria-label={open ? 'Close assistant' : 'Open assistant'}
      >
        {open ? <X className="size-6" /> : <MessageCircle className="size-6" />}
      </button>
    </>
  )
}
