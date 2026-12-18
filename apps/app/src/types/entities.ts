export interface User {
  id: number;
  name: string;
  email?: string;
  role: 'admin' | 'apartment_admin' | 'user' | 'guest';
  creator_id: number;
  apartment_id?: number;
  is_active: boolean;
  apartment?: Apartment;
  recurring_schedules?: RecurringSchedule[];
  one_time_access?: OneTimeAccess[];
}

export interface PIN {
  id: number;
  label: string;
  created_at: string;
  pin?: string;
}

export interface RFID {
  id: number;
  user_id: number;
  hashed_uuid: string;
  last_four_digits: string;
  label: string;
  creator_email: string;
  created_at: string;
}

export interface RecurringSchedule {
  id: number;
  user_id: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
}

export interface OneTimeAccess {
  id: number;
  user_id: number;
  start_date: string;
  end_date: string;
  start_time: string;
  end_time: string;
}

export interface Apartment {
  id: number;
  number: string;
  description: string;
  full_activity_log?: boolean;
  users?: User[];
}

export type ApiKeyScope = 'full' | 'unlock';

export interface ApiKey {
  key_suffix: string;
  description: string;
  created_at: string;
  is_active: boolean;
  user_id: number;
  scope?: ApiKeyScope;
  api_key?: string;
}

export interface AuthTokenResponse {
  access_token: string;
  user: User;
}

export interface GuestSchedulesResponse {
  recurring_schedules: RecurringSchedule[];
  one_time_access: OneTimeAccess[];
}

export interface AccessEvent {
  id: number;
  created_at: string;
  method: 'pin' | 'rfid' | 'remote_unlock' | 'unknown';
  outcome: 'granted' | 'denied';
  user_id?: number;
  user_name?: string;
  user_email?: string;
  actor_user_id?: number;
  actor_user_name?: string;
  credential_id?: number;
  credential_label?: string;
  apartment_id?: number;
  apartment_number?: string;
  reason?: string;
  source?: string;
  metadata: Record<string, unknown>;
  is_anonymized?: boolean;
}

export interface ActivityLogSettings {
  full_log_enabled: boolean;
  updated_at?: string | null;
}

export interface NotificationPreferences {
  own_access?: boolean;
  guest_access: boolean;
  guest_access_available: boolean;
  unmanaged_guest_access?: boolean;
  unmanaged_guest_access_available?: boolean;
}
