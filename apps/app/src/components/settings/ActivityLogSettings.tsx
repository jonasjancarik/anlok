import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { api, apiErrorMessage, authHeaders } from '../../lib/api';
import { ActivityLogSettings as ActivityLogSettingsData } from '../../types/entities';
import { Banner, Button, SectionCard, palette, styles as uiStyles } from '../common/ui';
import { ApartmentActivityLog } from './ApartmentActivityLog';

export const ActivityLogSettings = ({ token }: { token: string }) => {
  const [settings, setSettings] = useState<ActivityLogSettingsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get<ActivityLogSettingsData>('/settings/activity-log', {
        headers: authHeaders(token),
      });
      setSettings(response.data);
    } catch (nextError) {
      setError(apiErrorMessage(nextError, 'Couldn’t load the activity log setting. This door server may need an update.'));
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  const save = async (fullLogEnabled: boolean) => {
    setSaving(true);
    setError('');
    setSuccess('');
    try {
      const response = await api.put<ActivityLogSettingsData>(
        '/settings/activity-log',
        { full_log_enabled: fullLogEnabled },
        { headers: authHeaders(token) },
      );
      setSettings(response.data);
      setConfirming(false);
      setSuccess(
        fullLogEnabled
          ? 'The activity log now records who opened the door.'
          : 'New activity is recorded without names. Earlier entries keep the names they already have.',
      );
    } catch (nextError) {
      setError(apiErrorMessage(nextError, 'Couldn’t change the activity log setting. Try again.'));
    } finally {
      setSaving(false);
    }
  };

  const fullLog = settings?.full_log_enabled ?? false;

  const description = loading
    ? 'Loading…'
    : !settings
      ? undefined
      : fullLog
        ? 'The log records who opened the door, their apartment, and the PIN or card they used. Residents see their own entries and apartment admins see their apartment.'
        : 'The log records when the door was opened, how, and whether it was allowed, but not who opened it, unless you turn on names for an apartment below. That is enough to check that the reader and door work.';

  return (
    <SectionCard title="Door activity log" description={description}>
      {error ? <Banner type="error" text={error} /> : null}
      {success ? <Banner type="success" text={success} /> : null}

      {settings && !confirming ? (
        <View style={localStyles.statusRow}>
          <View style={[localStyles.statusIcon, fullLog ? localStyles.statusIconOn : null]}>
            <Feather name={fullLog ? 'user-check' : 'eye-off'} size={16} color={fullLog ? palette.danger : palette.primary} />
          </View>
          <Text style={localStyles.statusText}>
            {fullLog ? 'Names are recorded' : 'Names are not recorded'}
          </Text>
        </View>
      ) : null}

      {settings && fullLog ? (
        <>
          <Text style={uiStyles.subtleText}>
            Your building is responsible for handling this personal data under the GDPR.
          </Text>
          <Button
            title="Stop recording names"
            variant="secondary"
            loading={saving}
            icon={<Feather name="eye-off" size={16} color={palette.text} />}
            onPress={() => void save(false)}
          />
        </>
      ) : null}

      {settings && !fullLog && !confirming ? (
        <Button
          title="Record who opened the door"
          variant="secondary"
          icon={<Feather name="user-check" size={16} color={palette.text} />}
          onPress={() => {
            setSuccess('');
            setConfirming(true);
          }}
        />
      ) : null}

      {settings && !fullLog && !confirming ? <ApartmentActivityLog token={token} /> : null}

      {settings && !fullLog && confirming ? (
        <View style={localStyles.confirmPanel}>
          <View style={localStyles.confirmHeading}>
            <Feather name="alert-triangle" size={16} color={palette.danger} />
            <Text style={localStyles.confirmTitle}>Check the GDPR first</Text>
          </View>
          <Text style={localStyles.confirmText}>
            With this on, the server keeps a record of when each person came and went. That is personal data, and your building, not the Anlok developers, is responsible for it.
          </Text>
          <Text style={localStyles.confirmText}>
            Before you turn it on, make sure you have a legal reason to keep these records, that residents and guests know about it, and that you’ve decided how long to keep them and who may see them.
          </Text>
          <View style={localStyles.buttonRow}>
            <Button
              title="Cancel"
              variant="secondary"
              disabled={saving}
              onPress={() => setConfirming(false)}
              style={localStyles.flexButton}
            />
            <Button
              title="Turn on"
              variant="danger"
              loading={saving}
              onPress={() => void save(true)}
              style={localStyles.flexButton}
            />
          </View>
        </View>
      ) : null}

      {!loading && !settings ? (
        <Button title="Try again" variant="secondary" onPress={() => void load()} />
      ) : null}
    </SectionCard>
  );
};

const localStyles = StyleSheet.create({
  statusRow: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 10,
  },
  statusIcon: {
    alignItems: 'center',
    backgroundColor: '#E5F1EA',
    borderRadius: 16,
    height: 32,
    justifyContent: 'center',
    width: 32,
  },
  statusIconOn: {
    backgroundColor: '#F8E8E4',
  },
  statusText: {
    color: palette.text,
    fontSize: 15,
    fontWeight: '700',
  },
  confirmPanel: {
    backgroundColor: '#F8E8E4',
    borderColor: '#E5B7AF',
    borderRadius: 16,
    borderWidth: 1,
    gap: 10,
    padding: 14,
  },
  confirmHeading: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
  },
  confirmTitle: {
    color: palette.danger,
    fontSize: 15,
    fontWeight: '800',
  },
  confirmText: {
    color: palette.text,
    fontSize: 14,
    lineHeight: 20,
  },
  buttonRow: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 4,
  },
  flexButton: {
    flex: 1,
  },
});
