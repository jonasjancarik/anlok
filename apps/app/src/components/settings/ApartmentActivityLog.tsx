import React, { useCallback, useEffect, useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { api, apiErrorMessage, authHeaders } from '../../lib/api';
import { Apartment } from '../../types/entities';
import { Banner, Button, palette, styles as uiStyles } from '../common/ui';

const apartmentName = (apartment: Apartment) =>
  /^\d+$/.test(apartment.number) ? `Apartment ${apartment.number}` : apartment.number;

// Lets building admins record names for chosen apartments only, such as the
// one for contractors, while everyone else stays anonymous in the log.
export const ApartmentActivityLog = ({ token }: { token: string }) => {
  const [apartments, setApartments] = useState<Apartment[] | null>(null);
  const [confirmingId, setConfirmingId] = useState<number | null>(null);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const response = await api.get<Apartment[]>('/apartments', { headers: authHeaders(token) });
      setApartments(response.data);
    } catch (nextError) {
      setError(apiErrorMessage(nextError, 'Couldn’t load the apartments.'));
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  const save = async (apartment: Apartment, enabled: boolean) => {
    setSavingId(apartment.id);
    setError('');
    try {
      const response = await api.put<Apartment>(
        `/apartments/${apartment.id}`,
        { full_activity_log: enabled },
        { headers: authHeaders(token) },
      );
      setApartments((current) =>
        current?.map((item) => (item.id === apartment.id ? { ...item, ...response.data } : item)) ?? null,
      );
      setConfirmingId(null);
    } catch (nextError) {
      setError(apiErrorMessage(nextError, 'Couldn’t change this apartment’s log. Try again.'));
    } finally {
      setSavingId(null);
    }
  };

  // Older servers don't know about this setting and leave the field out.
  if (apartments && !apartments.some((item) => item.full_activity_log !== undefined)) {
    return null;
  }

  return (
    <View style={localStyles.container}>
      <Text style={localStyles.heading}>Record names for some apartments</Text>
      <Text style={uiStyles.subtleText}>
        Useful for an apartment that holds contractors, couriers or waste collectors. The log then shows who from that apartment came and when, and everyone else stays anonymous.
      </Text>
      {error ? <Banner type="error" text={error} /> : null}
      {!apartments && !error ? <Text style={uiStyles.subtleText}>Loading…</Text> : null}
      {apartments?.map((apartment) => {
        const enabled = Boolean(apartment.full_activity_log);
        const confirming = confirmingId === apartment.id;
        return (
          <View key={apartment.id} style={localStyles.apartment}>
            <View style={localStyles.row}>
              <View style={localStyles.textBlock}>
                <Text style={localStyles.title}>{apartmentName(apartment)}</Text>
                <Text style={uiStyles.subtleText}>
                  {enabled ? 'Names are recorded' : apartment.description || 'Names are not recorded'}
                </Text>
              </View>
              <Switch
                accessibilityLabel={`Record names for ${apartmentName(apartment)}`}
                value={enabled}
                disabled={savingId !== null}
                onValueChange={(next) => {
                  if (!next) {
                    void save(apartment, false);
                  } else {
                    // The switch stays off until the GDPR check is confirmed;
                    // tapping it again closes the check.
                    setConfirmingId(confirming ? null : apartment.id);
                  }
                }}
                trackColor={{ true: palette.danger, false: palette.border }}
              />
            </View>
            {confirming ? (
              <View style={localStyles.confirmPanel}>
                <View style={localStyles.confirmHeading}>
                  <Feather name="alert-triangle" size={16} color={palette.danger} />
                  <Text style={localStyles.confirmTitle}>Check the GDPR first</Text>
                </View>
                <Text style={localStyles.confirmText}>
                  The server will keep a record of when each person from {apartmentName(apartment)} came and went. That is personal data, and your building, not the Anlok developers, is responsible for it.
                </Text>
                <Text style={localStyles.confirmText}>
                  Make sure you have a legal reason to keep these records, that the people in this apartment know about it, and that you’ve decided how long to keep them and who may see them.
                </Text>
                <View style={localStyles.buttonRow}>
                  <Button
                    title="Cancel"
                    variant="secondary"
                    disabled={savingId !== null}
                    onPress={() => setConfirmingId(null)}
                    style={localStyles.flexButton}
                  />
                  <Button
                    title="Turn on"
                    variant="danger"
                    loading={savingId === apartment.id}
                    onPress={() => void save(apartment, true)}
                    style={localStyles.flexButton}
                  />
                </View>
              </View>
            ) : null}
          </View>
        );
      })}
    </View>
  );
};

const localStyles = StyleSheet.create({
  container: {
    borderTopColor: palette.border,
    borderTopWidth: 1,
    gap: 10,
    marginTop: 4,
    paddingTop: 14,
  },
  heading: {
    color: palette.text,
    fontSize: 15,
    fontWeight: '800',
  },
  apartment: {
    gap: 10,
  },
  row: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 12,
    paddingVertical: 4,
  },
  textBlock: {
    flex: 1,
    gap: 2,
  },
  title: {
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
  },
  flexButton: {
    flex: 1,
  },
});
