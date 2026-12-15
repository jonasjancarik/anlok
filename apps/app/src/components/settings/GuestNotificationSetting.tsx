import React, { useEffect, useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import { api, apiErrorMessage, authHeaders } from '../../lib/api';
import { NotificationPreferences } from '../../types/entities';
import { Banner, palette, styles as uiStyles } from '../common/ui';

export const GuestNotificationSetting = ({ token }: { token: string }) => {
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
        // Older door servers don't offer this setting, so leave it out.
        if (!cancelled) setPreferences(null);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  if (!preferences?.guest_access_available) {
    return null;
  }

  const change = async (update: Partial<Pick<NotificationPreferences, 'guest_access' | 'unmanaged_guest_access'>>) => {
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
      <View style={localStyles.row}>
        <View style={localStyles.textBlock}>
          <Text style={localStyles.title}>When my guests use the door</Text>
          <Text style={uiStyles.subtleText}>
            Get a notification when a guest from your apartment opens the door, or when they’re turned away because it’s outside the times you allowed.
          </Text>
        </View>
        <Switch
          accessibilityLabel="Notify me when my guests use the door"
          value={preferences.guest_access}
          disabled={saving}
          onValueChange={(next) => void change({ guest_access: next })}
          trackColor={{ true: palette.primary, false: palette.border }}
        />
      </View>
      {preferences.unmanaged_guest_access_available ? (
        <View style={localStyles.row}>
          <View style={localStyles.textBlock}>
            <Text style={localStyles.title}>Guests of apartments without an admin</Text>
            <Text style={uiStyles.subtleText}>
              Also get these notifications for guests of apartments that nobody manages, such as delivery and service people.
            </Text>
          </View>
          <Switch
            accessibilityLabel="Notify me about guests of apartments without an admin"
            value={Boolean(preferences.unmanaged_guest_access)}
            disabled={saving}
            onValueChange={(next) => void change({ unmanaged_guest_access: next })}
            trackColor={{ true: palette.primary, false: palette.border }}
          />
        </View>
      ) : null}
      {error ? <Banner type="error" text={error} /> : null}
    </View>
  );
};

const localStyles = StyleSheet.create({
  wrapper: {
    gap: 10,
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
