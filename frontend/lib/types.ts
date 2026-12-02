export interface User { id: number; email: string; role: "customer" | "admin" | "employee"; customer_id: number | null }
export interface Customer { id: number; full_name: string; email: string; phone: string | null; status: string; created_at: string }
export interface Account { id: number; account_number: string; customer_id: number; account_type: string; status: string; balance: string }
export interface Tx { id: number; reference: string; account_id: number; transaction_type: string; direction: string; amount: string; balance_after: string; description: string | null; created_at: string }
export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export const isStaff = (u: User) => u.role === "admin" || u.role === "employee";
