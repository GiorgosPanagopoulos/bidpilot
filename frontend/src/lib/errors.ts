import { ApiError } from "../api/client";

const BY_STATUS: Record<number, string> = {
  401: "Λάθος email ή κωδικός.",
  403: "Δεν έχετε δικαίωμα για αυτή την ενέργεια.",
  404: "Δεν βρέθηκε.",
  409: "Το έγγραφο του διαγωνισμού δεν έχει φορτωθεί ακόμα.",
  429: "Συμπληρώθηκε το ημερήσιο όριο του demo. Δοκιμάστε ξανά αύριο.",
};

/** User-facing Greek message for a failed call; the API itself speaks English. */
export function errorMessage(e: unknown, fallback: string): string {
  if (e instanceof ApiError) {
    if (e.status === 403 && e.detail === "Inactive account")
      return "Ο λογαριασμός είναι ανενεργός.";
    if (e.status >= 500) return "Σφάλμα στον server. Δοκιμάστε ξανά σε λίγο.";
    return BY_STATUS[e.status] ?? fallback;
  }
  if (e instanceof TypeError) return "Δεν υπάρχει σύνδεση με τον server.";
  return fallback;
}
