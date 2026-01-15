import { create } from 'zustand'

interface ChatState {
  currentConversationId: string | null
  conversations: Array<{
    id: string
    subject: string
    lastMessage: string
    timestamp: Date
  }>
  setCurrentConversationId: (id: string | null) => void
  addConversation: (conversation: {
    id: string
    subject: string
    lastMessage: string
    timestamp: Date
  }) => void
}

export const useChatStore = create<ChatState>((set) => ({
  currentConversationId: null,
  conversations: [],
  setCurrentConversationId: (id) => set({ currentConversationId: id }),
  addConversation: (conversation) =>
    set((state) => ({
      conversations: [conversation, ...state.conversations],
    })),
}))
