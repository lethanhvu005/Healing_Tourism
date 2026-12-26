import { useQuery } from '@tanstack/react-query';
import { ApiError } from '../../services/api/authBookingApi';
export interface Block { type: 'paragraph' | 'heading' | 'quote' | 'bullet' | 'link'; text: string; url?: string }
export interface Entry { id: string; slug: string; kind: string; title: string; summary: string; blocks: Block[]; imageUrl: string; category: string | null; seoTitle: string; seoDescription: string }
export interface PageData<T> { data: T[]; meta: { page: number; totalPages: number; totalItems: number } }
export async function contentCategories(signal?: AbortSignal) {
  const rows: Array<{ slug: string; name: string }> = [];
  for (let page = 1; ; page++) {
    const result = await contentRead<PageData<{ slug: string; name: string }>>(`categories/?pageSize=50&page=${page}`, signal);
    rows.push(...result.data);
    if (page >= result.meta.totalPages) return rows;
  }
}
export async function contentRead<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1/content/${path}`, { credentials: 'include', signal });
  const data = await response.json();
  if (!response.ok) throw new ApiError(data.detail || 'Không thể tải nội dung.', response.status, data.code);
  return data;
}
export function useSiteContent() {
  return useQuery({ queryKey: ['content', 'site'], queryFn: ({ signal }) => contentRead<PageData<Entry>>('entries/?kind=CONFIG&pageSize=50', signal), staleTime: 120_000 });
}

