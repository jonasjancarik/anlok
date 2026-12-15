import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { canOfferAccessNotifications, registerForAccessNotifications } from '../lib/notifications';
import { User } from '../types/entities';
import { Button, palette } from './common/ui';

const dismissedKey = (userId: number) => `door-control/notification-offer-dismissed/${userId}`;

/**
 * After sign-in, asks apartment admins once whether they want notifications,
 * so they hear when their guests use the door without digging through settings.
 */
export const NotificationOffer = ({
  token,
  user,
  onVisibleChange,
}: {
  token: string;
  user: User;
  onVisibleChange?: (visible: boolean) => void;
}) => {
  const [visible, setVisible] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const offered = user.role === 'apartment_admin' || user.role === 'admin';

  useEffect(() => {
    if (!offered) {
      return;
    }
    let cancelled = false;
    void (async () => {
      const dismissed = await AsyncStorage.getItem(dismissedKey(user.id)).catch(() => null);
      if (dismissed || !(await canOfferAccessNotifications())) {
        return;
      }
      if (!cancelled) setVisible(true);
    })();
    return () => {
      cancelled = true;
    };
  }, [offered, user.id]);

  useEffect(() => {
    onVisibleChange?.(visible);
  }, [onVisibleChange, visible]);

  if (!visible) {
    return null;
  }

  const dismiss = () => {
    setVisible(false);
    void AsyncStorage.setItem(dismissedKey(user.id), '1').catch(() => undefined);
  };

  const turnOn = async () => {
    setSaving(true);
    setMessage('');
    const result = await registerForAccessNotifications(token);
    setSaving(false);
    if (result.status === 'registered') {
      dismiss();
      return;
    }
    if (result.status === 'denied') {
      setMessage('Notifications are blocked for Anlok. You can allow them in your phone’s settings and turn them on later under Settings → Account.');
      return;
    }
    setMessage('Couldn’t turn on notifications. You can try again later under Settings → Account.');
  };

  return (
    <View style={offerStyles.card}>
      <View style={offerStyles.titleRow}>
        <View style={offerStyles.icon}>
          <Feather name="bell" size={16} color={palette.primary} />
        </View>
        <Text style={offerStyles.title}>Know when your guests arrive</Text>
      </View>
      <Text style={offerStyles.body}>
        Get a notification when your guests open the door, or when they’re turned away outside the times you allowed.
      </Text>
      {message ? <Text style={offerStyles.message}>{message}</Text> : null}
      <View style={offerStyles.buttons}>
        <Button
          title={message ? 'Close' : 'Not now'}
          variant="secondary"
          disabled={saving}
          onPress={dismiss}
          style={offerStyles.button}
        />
        {message ? null : (
          <Button
            title="Turn on"
            loading={saving}
            icon={<Feather name="bell" size={16} color="#fff" />}
            onPress={() => void turnOn()}
            style={offerStyles.button}
          />
        )}
      </View>
    </View>
  );
};

const offerStyles = StyleSheet.create({
  card: {
    alignSelf: 'stretch',
    backgroundColor: palette.card,
    borderColor: palette.border,
    borderRadius: 14,
    borderWidth: 1,
    gap: 8,
    maxWidth: 480,
    padding: 12,
  },
  titleRow: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 10,
  },
  icon: {
    alignItems: 'center',
    backgroundColor: palette.primarySoft,
    borderRadius: 8,
    height: 30,
    justifyContent: 'center',
    width: 30,
  },
  title: {
    color: palette.text,
    flex: 1,
    fontSize: 15,
    fontWeight: '700',
  },
  body: {
    color: palette.muted,
    fontSize: 14,
    lineHeight: 20,
  },
  message: {
    color: palette.danger,
    fontSize: 14,
    lineHeight: 20,
  },
  buttons: {
    flexDirection: 'row',
    gap: 10,
  },
  button: {
    flex: 1,
  },
});
