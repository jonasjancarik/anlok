import React, { useEffect, useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import { api, apiErrorMessage, authHeaders } from '../../lib/api';
import { NotificationPreferences } from '../../types/entities';
import { Banner, palette, styles as uiStyles } from '../common/ui';

type PreferenceUpdate = Partial<
  Pick<NotificationPreferences, 'own_access' | 'guest_access' | 'unmanaged_guest_access'>
>;

const PreferenceRow = ({
  title,
  description,
  value,
  disabled,
  onChange,
}: {
  title: string;
  description: string;
  value: boolean;
  disabled: boolean;
  onChange: (next: boolean) => void;
}) => (
  <View style={localStyles.row}>
    <View style={localStyles.textBlock}>
      <Text style={localStyles.title}>{title}</Text>
      <Text style={uiStyles.subtleText}>{description}</Text>
    </View>
    <Switch
      accessibilityLabel={title}
      value={value}
      disabled={disabled}
      onValueChange={onChange}
      trackColor={{ true: palette.primary, false: palette.border }}
    />
  </View>
);

export const NotificationPreferenceSwitches = ({ token }: { token: string }) => {
  const [preferences, setPreferences] = useState<NotificationPreferences | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    api
      .get<NotificationPreferences>('/notification-preferences', { headers: authHeaders(token) })
      .then((response) => {
        if (!cancelled) setPreferences(response.data);
      })
      .catch(() => {
        // Older door servers don't offer these settings, so leave them out.
        if (!cancelled) setPreferences(null);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  if (!preferences) {
    return null;
  }

  const change = async (update: PreferenceUpdate) => {
    const previous = preferences;
    setPreferences({ ...preferences, ...update });
    setSaving(true);
    setError('');
    try {
      const response = await api.put<NotificationPreferences>('/notification-preferences', update, {
        headers: authHeaders(token),
      });
      setPreferences(response.data);
    } catch (nextError) {
      setPreferences(previous);
      setError(apiErrorMessage(nextError, 'Couldn’t save this setting. Try again.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <View style={localStyles.wrapper}>
      {preferences.own_access !== undefined ? (
        <PreferenceRow
          title="When I open the door"
          description="Get a notification each time your PIN, card or the app opens the door. You’re always told when someone tries your PIN or card and is turned away."
          value={preferences.own_access}
          disabled={saving}
          onChange={(next) => void change({ own_access: next })}
        />
      ) : null}
      {preferences.guest_access_available ? (
        <PreferenceRow
          title="When my guests use the door"
          description="Get a notification when a guest from your apartment opens the door, or when they’re turned away because it’s outside the times you allowed."
          value={preferences.guest_access}
          disabled={saving}
          onChange={(next) => void change({ guest_access: next })}
        />
      ) : null}
      {preferences.unmanaged_guest_access_available ? (
        <PreferenceRow
          title="Guests of apartments without an admin"
          description="Also get these notifications for guests of apartments that nobody manages, such as delivery and service people."
          value={Boolean(preferences.unmanaged_guest_access)}
          disabled={saving}
          onChange={(next) => void change({ unmanaged_guest_access: next })}
        />
      ) : null}
      {error ? <Banner type="error" text={error} /> : null}
    </View>
  );
};

const localStyles = StyleSheet.create({
  wrapper: {
    gap: 12,
  },
  row: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 12,
  },
  textBlock: {
    flex: 1,
    gap: 4,
  },
  title: {
    color: palette.text,
    fontSize: 15,
    fontWeight: '600',
  },
});
