/** Ommaviy platforma: ro'yxatdan o'tish, obuna, AI tahlil (tiplar — OpenAPI sxemasidan). */
import { useQuery } from "@tanstack/react-query";

import type { components } from "@/api/schema";
import { api } from "@/lib/api";

type S = components["schemas"];
export type Flow = S["Flow"];
export type FlowStatus = S["FlowStatus"];
export type MySubscription = S["MySubscription"];
export type Contacts = S["Contacts"];
export type AiResult = S["AiResult"];

export const FALLBACK_CONTACTS: Contacts = {
  name: "Nematov Otabek",
  telegram: "@jasurovich_O",
  phone: "+998 99 031 30 60",
  email: "",
};

export const useContacts = () =>
  useQuery({
    queryKey: ["saas", "contacts"],
    queryFn: () => api<Contacts>("/saas/contacts/", {}, false),
    staleTime: 60 * 60_000,
    placeholderData: FALLBACK_CONTACTS,
  });

export const useSubscription = () =>
  useQuery({
    queryKey: ["saas", "subscription"],
    queryFn: () => api<MySubscription>("/saas/subscription/"),
    staleTime: 5 * 60_000,
  });

export function telegramHref(handle: string): string {
  return `https://t.me/${handle.replace(/^@/, "")}`;
}

export function phoneHref(phone: string): string {
  return `tel:+${phone.replace(/\D/g, "")}`;
}
