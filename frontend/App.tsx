
// @ts-ignore -- CSS is handled by the app bundler; TypeScript has no declaration for it.
import "./global.css";

import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  Text,
  TextInput,
  View,
} from "react-native";

import { api, API_URL, getToken, setToken } from "./src/api";

const today = () => new Date().toISOString().slice(0, 10);

function Btn({ title, onPress, pale = false }: any) {
  return (
    <Pressable
      onPress={onPress}
      className={`rounded-xl px-4 py-3 ${
        pale ? "bg-slate-100" : "bg-blue-700"
      }`}
    >
      <Text
        className={`text-center font-bold ${
          pale ? "text-slate-800" : "text-white"
        }`}
      >
        {title}
      </Text>
    </Pressable>
  );
}

function Field({
  label,
  value,
  onChangeText,
  placeholder,
  secure = false,
}: any) {
  return (
    <View className="mb-3">
      <Text className="mb-1 font-semibold text-slate-700">
        {label}
      </Text>

      <TextInput
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        secureTextEntry={secure}
        autoCapitalize="none"
        className="rounded-xl border border-slate-300 bg-white px-3 py-3 text-slate-900"
      />
    </View>
  );
}

function Card({ children }: any) {
  return (
    <View className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
      {children}
    </View>
  );
}

export default function App() {
  const [user, setUser] = useState<any>(null);
  const [mode, setMode] = useState("login");
  const [role, setRole] = useState("patient");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [doctors, setDoctors] = useState<any[]>([]);
  const [specialty, setSpecialty] = useState("");
  const [doctor, setDoctor] = useState<any>(null);

  const [date, setDate] = useState(today());
  const [slots, setSlots] = useState<any[]>([]);
  const [appointments, setAppointments] = useState<any[]>([]);

  const [tab, setTab] = useState("doctors");

  const [dashDate, setDashDate] = useState(today());
  const [notes, setNotes] = useState("");
  const [diagnosis, setDiagnosis] = useState("");
  const [activeId, setActiveId] = useState<number | null>(null);

  // Normalize the role received from the backend.
  // This supports both "DOCTOR" and "doctor".
  const userRole = String(user?.role ?? "").toLowerCase();

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError("");

    try {
      await fn();
    } catch (e: any) {
      setError(e.message || "Request failed");
    } finally {
      setBusy(false);
    }
  };

  // Load doctors
  const loadDoctors = async () => {
    const d = await api<any>(
      `/api/doctors/${
        specialty
          ? `?specialty=${encodeURIComponent(specialty)}`
          : ""
      }`
    );

    setDoctors(Array.isArray(d) ? d : d.items || []);
  };

  // Load patient appointments
  const loadPatient = async () => {
    const d = await api<any>("/api/appointments/my");

    setAppointments(Array.isArray(d) ? d : d.items || []);
  };

  // Load doctor dashboard
  const loadDash = async () => {
    const d = await api<any>(
      `/api/appointments/doctor/dashboard?appointment_date=${dashDate}`
    );

    setAppointments(
      Array.isArray(d) ? d : d.appointments || []
    );
  };

  // Load data according to logged-in user's role
  useEffect(() => {
    if (userRole === "patient") {
      loadDoctors().catch((e) => setError(e.message));
      loadPatient().catch((e) => setError(e.message));
    }

    if (userRole === "doctor") {
      loadDash().catch((e) => setError(e.message));
    }
  }, [user?.id, userRole]);

  // LIVE AVAILABILITY: subscribe to updates for the selected doctor's date.
  // When another patient books/cancels, reload the available slots automatically.
  useEffect(() => {
    if (userRole !== "patient" || !doctor?.id || !date) {
      return;
    }

    const token = getToken();
    if (!token) {
      return;
    }

    const websocketBaseUrl = API_URL
      .replace(/^https:/, "wss:")
      .replace(/^http:/, "ws:");

    const websocketUrl =
      `${websocketBaseUrl}/ws/doctors/${doctor.id}/availability` +
      `?appointment_date=${encodeURIComponent(date)}` +
      `&token=${encodeURIComponent(token)}`;

    let isActive = true;
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (!isActive) return;

      socket = new WebSocket(websocketUrl);

      socket.onmessage = async (event) => {
        if (!isActive) return;

        try {
          const message = JSON.parse(event.data);

          if (
            message.event === "availability_changed" &&
            Number(message.doctor_id) === Number(doctor.id) &&
            message.appointment_date === date
          ) {
            const latestAvailability = await api<any>(
              `/api/appointments/doctors/${doctor.id}/available-slots?appointment_date=${encodeURIComponent(date)}`
            );

            if (isActive) {
              setSlots(latestAvailability.available_slots || []);
            }
          }
        } catch (e: any) {
          if (isActive) {
            setError(e.message || "Unable to refresh available slots.");
          }
        }
      };

      socket.onclose = () => {
        if (isActive) {
          reconnectTimer = setTimeout(connect, 3000);
        }
      };

      socket.onerror = () => {
        socket?.close();
      };
    };

    connect();

    return () => {
      isActive = false;

      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
      }

      socket?.close();
    };
  }, [doctor?.id, date, user?.id, userRole]);

  // Login and registration
 
          
    const auth = () =>
      run(async () => {
      if (mode === "register") {
      // First create the account
        await api<any>("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({
           name,
           email,
           password,
           role: role.toLowerCase(),
        }),
      });
    }

    // Login after registration, or directly for existing users
    const response = await api<any>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email,
        password,
      }),
    });

    const token = response.access_token || response.token;

    if (!token) {
      throw new Error(
        "Login API did not return an access token."
      );
    }

    // Save JWT token
    setToken(token);

    // Fetch logged-in user details
    const currentUser = await api<any>("/api/auth/me");

    setUser(currentUser);
  });

    

  // Sign out
  const signOut = () => {
    setToken(null);
    setUser(null);
    setDoctor(null);
    setAppointments([]);
    setDoctors([]);
    setSlots([]);
    setError("");
    setMode("login");
  };

  // Select doctor and load available slots
  
  const choose = (selectedDoctor: any) =>
    run(async () => {
    setDoctor(selectedDoctor);
    setSlots([]);

    const response = await api<any>(
      `/api/appointments/doctors/${selectedDoctor.id}/available-slots?appointment_date=${date}`
    );

    setSlots(response.available_slots || []);
  });


  // Book appointment
  const book = (slot: any) =>
    run(async () => {
      await api("/api/appointments/book", {
        method: "POST",
        body: JSON.stringify({
          doctor_id: doctor.id,
          appointment_date: date,
          start_time: slot.start_time,
        }),
      });

      setDoctor(null);
      setSlots([]);

      await loadPatient();
    });

  // Login / Registration screen
  if (!user) {
    return (
      <View className="flex-1 justify-center bg-slate-50 px-5">
        <View className="mx-auto w-full max-w-md">
          <Text className="mb-1 text-3xl font-extrabold text-slate-900">
            CarePoint
          </Text>

          <Text className="mb-6 text-slate-500">
            Hospital Scheduling System
          </Text>

          <Card>
            <Text className="mb-4 text-xl font-bold">
              {mode === "login"
                ? "Welcome back"
                : "Create account"}
            </Text>

            {mode === "register" && (
              <>
                <Field
                  label="Full name"
                  value={name}
                  onChangeText={setName}
                  placeholder="Your name"
                />

                <Text className="mb-2 font-semibold">
                  Register as
                </Text>

                <View className="mb-3 flex-row gap-2">
                  <Btn
                    title="Patient"
                    pale={role !== "patient"}
                    onPress={() => setRole("patient")}
                  />

                  <Btn
                    title="Doctor"
                    pale={role !== "doctor"}
                    onPress={() => setRole("doctor")}
                  />
                </View>
              </>
            )}

            <Field
              label="Email"
              value={email}
              onChangeText={setEmail}
              placeholder="email@example.com"
            />

            <Field
              label="Password"
              value={password}
              onChangeText={setPassword}
              placeholder="Password"
              secure
            />

            {error ? (
              <Text className="mb-3 text-red-600">
                {error}
              </Text>
            ) : null}

            <Btn
              title={
                busy
                  ? "Please wait..."
                  : mode === "login"
                    ? "Sign in"
                    : "Register"
              }
              onPress={auth}
            />

            <Pressable
              onPress={() => {
                setMode(
                  mode === "login" ? "register" : "login"
                );
                setError("");
              }}
              className="mt-4"
            >
              <Text className="text-center text-blue-700">
                {mode === "login"
                  ? "Create an account"
                  : "Already registered? Sign in"}
              </Text>
            </Pressable>
          </Card>

          <Text className="text-center text-xs text-slate-400">
            Backend: {API_URL}
          </Text>
        </View>
      </View>
    );
  }

  // Main application screen
  return (
    <View className="flex-1 bg-slate-50">
      <View className="border-b border-slate-200 bg-white px-5 py-4">
        <View className="mx-auto w-full max-w-5xl flex-row items-center justify-between">
          <View>
            <Text className="text-xl font-extrabold text-slate-900">
              CarePoint
            </Text>

            <Text className="text-xs text-slate-500">
              {user.name} · {user.role}
            </Text>
          </View>

          <Btn
            title="Sign out"
            pale
            onPress={signOut}
          />
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{
          alignItems: "center",
          padding: 16,
        }}
      >
        <View className="w-full max-w-5xl">
          {error ? (
            <Text className="mb-3 rounded-xl bg-amber-50 p-3 text-amber-800">
              {error}
            </Text>
          ) : null}

          {/* PATIENT PORTAL */}
          {userRole === "patient" ? (
            <>
              <Text className="mb-4 text-2xl font-bold text-slate-900">
                Patient portal
              </Text>

              <View className="mb-4 flex-row gap-2">
                <Btn
                  title="Find doctors"
                  pale={tab !== "doctors"}
                  onPress={() => setTab("doctors")}
                />

                <Btn
                  title="My appointments"
                  pale={tab !== "appointments"}
                  onPress={() => {
                    setTab("appointments");
                    run(loadPatient);
                  }}
                />
              </View>

              {tab === "doctors" ? (
                doctor ? (
                  <Card>
                    <Text className="mb-2 text-xl font-bold">
                      {doctor.name || `Doctor #${doctor.id}`}
                    </Text>

                    <Text className="mb-3 text-slate-500">
                      {doctor.specialty}
                    </Text>

                    <Field
                      label="Date (YYYY-MM-DD)"
                      value={date}
                      onChangeText={setDate}
                    />

                    <Btn
                      title="Load slots"
                      onPress={() => choose(doctor)}
                    />

                    <View className="mt-3 flex-row flex-wrap gap-2">
                      {slots.map((slot, index) => (
                        <Pressable
                          key={index}
                          onPress={() => book(slot)}
                          className="rounded-lg bg-blue-50 px-3 py-2"
                        >
                          <Text className="font-semibold text-blue-800">
                            {slot.start_time} – {slot.end_time}
                          </Text>
                        </Pressable>
                      ))}
                    </View>

                    <Pressable
                      onPress={() => {
                        setDoctor(null);
                        setSlots([]);
                      }}
                      className="mt-3"
                    >
                      <Text className="text-blue-700">
                        Back to doctors
                      </Text>
                    </Pressable>
                  </Card>
                ) : (
                  <>
                    <Card>
                      <Field
                        label="Filter by specialty"
                        value={specialty}
                        onChangeText={setSpecialty}
                        placeholder="Cardiology"
                      />

                      <Btn
                        title="Search"
                        onPress={() => run(loadDoctors)}
                      />
                    </Card>

                    {doctors.map((d, index) => (
                      <Card key={d.id || index}>
                        <Text className="text-lg font-bold text-slate-900">
                          {d.name || `Doctor #${d.id}`}
                        </Text>

                        <Text className="mb-3 text-slate-500">
                          {d.specialty || "Specialist"}
                        </Text>

                        <Btn
                          title="View slots"
                          onPress={() => choose(d)}
                        />
                      </Card>
                    ))}
                  </>
                )
              ) : (
                appointments.map((a) => (
                  <Card key={a.id}>
                    <Text className="font-bold">
                      Appointment #{a.id}
                    </Text>

                    <Text className="my-1 text-slate-600">
                      {a.appointment_date} · {a.start_time}–
                      {a.end_time}
                    </Text>

                    <Text className="mb-3 text-slate-500">
                      {a.status}
                    </Text>

                    {String(a.status).toUpperCase() ===
                      "SCHEDULED" && (
                      <Btn
                        title="Cancel appointment"
                        pale
                        onPress={() =>
                          run(async () => {
                            await api(
                              `/api/appointments/${a.id}/cancel`,
                              {
                                method: "PATCH",
                              }
                            );

                            await loadPatient();
                          })
                        }
                      />
                    )}
                  </Card>
                ))
              )}
            </>
          ) : userRole === "doctor" ? (
            /* DOCTOR DASHBOARD */
            <>
              <Text className="mb-4 text-2xl font-bold text-slate-900">
                Doctor dashboard
              </Text>

              <Card>
                <Field
                  label="Date (YYYY-MM-DD)"
                  value={dashDate}
                  onChangeText={setDashDate}
                />

                <Btn
                  title="Load appointments"
                  onPress={() => run(loadDash)}
                />
              </Card>

              {appointments.map((a) => (
                <Card key={a.id}>
                  <Text className="font-bold">
                    Appointment #{a.id}
                  </Text>

                  <Text className="text-slate-600">
                    {a.patient_name || `Patient #${a.patient_id}`}
                  </Text>

                  <Text className="text-slate-600">
                    {a.appointment_date} · {a.start_time}–
                    {a.end_time}
                  </Text>

                  <Text className="mb-3 text-slate-500">
                    {a.status}
                  </Text>

                  {String(a.status).toUpperCase() ===
                    "SCHEDULED" && (
                    <Btn
                      title="Start consultation"
                      onPress={() =>
                        run(async () => {
                          await api(
                            `/api/appointments/${a.id}/start`,
                            {
                              method: "PATCH",
                            }
                          );

                          await loadDash();
                        })
                      }
                    />
                  )}

                  {String(a.status).toUpperCase() ===
                    "IN_PROGRESS" && (
                    <>
                      <Field
                        label="Notes"
                        value={
                          activeId === a.id ? notes : ""
                        }
                        onChangeText={(value: string) => {
                          setActiveId(a.id);
                          setNotes(value);
                        }}
                        placeholder="Consultation notes"
                      />

                      <Field
                        label="Diagnosis"
                        value={
                          activeId === a.id ? diagnosis : ""
                        }
                        onChangeText={(value: string) => {
                          setActiveId(a.id);
                          setDiagnosis(value);
                        }}
                        placeholder="Diagnosis"
                      />

                      <Btn
                        title="Complete consultation"
                        onPress={() =>
                          run(async () => {
                            await api(
                              `/api/appointments/${a.id}/complete`,
                              {
                                method: "PATCH",
                                body: JSON.stringify({
                                  notes,
                                  diagnosis,
                                }),
                              }
                            );

                            setNotes("");
                            setDiagnosis("");
                            setActiveId(null);

                            await loadDash();
                          })
                        }
                      />
                    </>
                  )}
                </Card>
              ))}
            </>
          ) : (
            <Card>
              <Text className="font-semibold text-red-600">
                Unknown user role. Please sign out and sign in again.
              </Text>
            </Card>
          )}

          {busy && (
            <ActivityIndicator
              className="my-4"
              color="#1d4ed8"
            />
          )}

          <Text className="mt-4 text-xs text-slate-400">
            Hospital Scheduling System
          </Text>
        </View>
      </ScrollView>
    </View>
  );
}
