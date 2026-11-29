// Optics and arena lighting inputs for the existing Unreal presentation director.
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace AegisBroadcast
{
enum class Shot
{
    HardCamera,
    Traversal,
    ArenaWide,
    EntranceTracking,
    RingsideHandheld,
    EntranceReveal,
    EntrancePose,
    PyroWide,
    RingIntroduction,
    Faceoff,
    ActionInsert,
    RefereeCount,
    VictoryFollow,
    VictoryPose,
};

struct LensProfile
{
    double FStop;
    double MotionBlur;
    bool Handheld;
    bool PullFromForeground;
};

constexpr LensProfile LensFor(Shot ShotType)
{
    switch (ShotType)
    {
    case Shot::EntranceTracking:  return {6.3, 0.08, false, false};
    case Shot::RingsideHandheld:  return {6.3, 0.10, true,  false};
    case Shot::EntranceReveal:    return {5.6, 0.06, false, true};
    case Shot::EntrancePose:      return {4.5, 0.04, false, false};
    case Shot::RingIntroduction:  return {6.3, 0.04, false, false};
    case Shot::Faceoff:           return {8.0, 0.00, false, false};
    case Shot::ActionInsert:      return {8.0, 0.00, false, false};
    case Shot::RefereeCount:       return {9.0, 0.00, false, false};
    case Shot::VictoryFollow:     return {6.3, 0.06, false, false};
    case Shot::VictoryPose:       return {4.5, 0.04, false, false};
    default:                     return {0.0, 0.00, false, false};
    }
}

inline double NonnegativeTime(double Seconds)
{
    return std::isfinite(Seconds) ? std::max(0.0, Seconds) : 0.0;
}

inline double SmoothStep(double T)
{
    T = std::clamp(T, 0.0, 1.0);
    return T * T * (3.0 - 2.0 * T);
}

struct ShotInput
{
    Shot Kind = Shot::HardCamera;
    std::uint64_t Id = 0;
    double DeltaSeconds = 0.0;
    bool CameraCut = false;
    bool DepthOfFieldEnabled = true;
    bool HandheldEnabled = true;
    bool MotionBlurEnabled = true;
    // Distances along the lens axis, measured from the current camera in cm.
    double NearSubject = 0.0;
    double FarSubject = 0.0;
    double Foreground = 0.0;
};

struct Optics
{
    double FStop = 0.0;
    double FocusDistance = 0.0; // Zero requests disabled depth of field.
    double MotionBlur = 0.0;
    double RightOffset = 0.0;
    double HeightOffset = 0.0;
    double YawOffset = 0.0;
    double PitchOffset = 0.0;
    bool ResetCameraHistory = false;
};

class ShotOptics
{
public:
    static constexpr double FocusPullSeconds = 0.35;

    // Supply each view's stable shot ID until the director changes shot.
    // CameraCut also handles skip, restart or a discontinuous reframe.
    Optics Update(const ShotInput& Input)
    {
        const bool FirstFrame = !Active || Input.Id != CurrentId || Input.Kind != CurrentShot || Input.CameraCut;
        const LensProfile Profile = LensFor(Input.Kind);
        if (FirstFrame)
        {
            Active = true;
            CurrentId = Input.Id;
            CurrentShot = Input.Kind;
            Age = 0.0;
            PullStart = Profile.PullFromForeground && ValidDistance(Input.Foreground) &&
                ValidDistance(Input.NearSubject) ? std::clamp(Input.Foreground, 10.0, 100000.0) : 0.0;
        }
        else
        {
            Age = std::min(86400.0, Age + NonnegativeTime(Input.DeltaSeconds));
        }

        Optics Result;
        Result.ResetCameraHistory = FirstFrame;
        Result.MotionBlur = Input.MotionBlurEnabled ? Profile.MotionBlur : 0.0;
        if (Input.DepthOfFieldEnabled && Profile.FStop > 0.0 && ValidDistance(Input.NearSubject))
        {
            const double Near = std::clamp(Input.NearSubject, 10.0, 100000.0);
            const double Far = ValidDistance(Input.FarSubject) ?
                std::clamp(Input.FarSubject, Near, 100000.0) : Near;
            // Balance sharpness for two wrestlers or a referee and both shoulders.
            const double Target = 2.0 * Near / (1.0 + Near / Far);
            const double Pull = SmoothStep(Age / FocusPullSeconds);
            Result.FocusDistance = PullStart > 0.0 ? PullStart + (Target - PullStart) * Pull : Target;
            Result.FStop = Profile.FStop;
        }
        if (Profile.Handheld && Input.HandheldEnabled)
        {
            const double Ease = SmoothStep(Age / 0.28);
            const double Phase = static_cast<double>(Input.Id % 97) * 0.17;
            Result.RightOffset = Ease * 0.85 * std::sin(4.1 * Age + Phase);
            Result.HeightOffset = Ease * 0.55 * std::sin(5.2 * Age + Phase * 0.68);
            Result.YawOffset = Ease * 0.12 * std::sin(3.4 * Age + Phase);
            Result.PitchOffset = Ease * 0.15 * std::sin(4.6 * Age + Phase);
        }
        return Result;
    }

private:
    static bool ValidDistance(double Distance)
    {
        return std::isfinite(Distance) && Distance > 0.0;
    }

    bool Active = false;
    std::uint64_t CurrentId = 0;
    Shot CurrentShot = Shot::HardCamera;
    double Age = 0.0;
    double PullStart = 0.0;
};

enum class VenueCue
{
    Match, Entrance, CodyReveal, StagePyro, CellLower, CellRoof, Victory,
    ShowOpen, RampWalk, EntrancePose,
};
enum class LightChannel
{
    RingKey, RingFill, RingRim, CrowdFront, CrowdMiddle, CrowdUpper,
    Stage, Cell, ArenaHaze, PortalFog,
    StageUpBeam, StageDownBeam, OverheadBeam, RampFollow, PoseKey, CellShaft, BeamMotion,
    Count,
};
using LightLevels = std::array<double, static_cast<std::size_t>(LightChannel::Count)>;

constexpr std::size_t ChannelIndex(LightChannel Channel)
{
    return static_cast<std::size_t>(Channel);
}

// Relative to calibrated Unreal fixture and material baselines. Crowd tiers
// bind independently. Calibrate exposure once against the ring view.
constexpr LightLevels HouseLevelsFor(VenueCue Cue)
{
    switch (Cue)
    {
    //             key   fill  rim   front middle upper stage cell  haze  portal
    case VenueCue::Match:
        return {1.00, 0.68, 1.08, 0.90, 0.44, 0.16, 0.10, 0.44, 0.14, 0.00};
    case VenueCue::ShowOpen:
        return {0.32, 0.22, 0.39, 0.48, 0.22, 0.08, 0.78, 0.15, 0.34, 0.00};
    case VenueCue::Entrance:
    case VenueCue::StagePyro:
        return {0.38, 0.28, 0.46, 0.62, 0.29, 0.10, 1.00, 0.15, 0.32, 0.00};
    case VenueCue::CodyReveal:
        return {0.38, 0.28, 0.46, 0.62, 0.29, 0.10, 1.00, 0.15, 0.32, 1.00};
    case VenueCue::RampWalk:
        return {0.42, 0.32, 0.47, 0.62, 0.29, 0.10, 0.55, 0.15, 0.24, 0.00};
    case VenueCue::EntrancePose:
        return {0.48, 0.32, 0.51, 0.51, 0.22, 0.08, 0.18, 0.15, 0.18, 0.00};
    case VenueCue::CellLower:
        return {0.68, 0.40, 0.76, 0.66, 0.29, 0.12, 0.13, 1.00, 0.25, 0.00};
    case VenueCue::CellRoof:
        return {1.00, 0.68, 1.08, 0.90, 0.44, 0.16, 0.10, 1.04, 0.12, 0.00};
    case VenueCue::Victory:
        return {1.02, 0.68, 1.22, 0.90, 0.40, 0.15, 0.14, 0.44, 0.14, 0.00};
    }
    return {};
}

constexpr std::array<double, 7> BeamLevelsFor(VenueCue Cue)
{
    switch (Cue)
    {
    //                         up   down  truss  follow pose  cell  motion
    case VenueCue::ShowOpen:      return {0.85, 0.55, 0.48, 0.00, 0.00, 0.00, 1.00};
    case VenueCue::CodyReveal:    return {0.58, 0.82, 0.14, 0.00, 0.00, 0.00, 0.26};
    case VenueCue::Entrance:      return {0.72, 0.62, 0.30, 0.10, 0.00, 0.00, 0.56};
    case VenueCue::StagePyro:     return {0.28, 0.35, 0.12, 0.10, 0.00, 0.00, 0.00};
    case VenueCue::RampWalk:      return {0.30, 0.24, 0.21, 0.65, 0.00, 0.00, 0.22};
    case VenueCue::EntrancePose:  return {0.05, 0.05, 0.04, 0.00, 0.64, 0.00, 0.00};
    case VenueCue::CellLower:     return {0.00, 0.00, 0.00, 0.00, 0.00, 0.55, 0.00};
    case VenueCue::CellRoof:      return {0.00, 0.00, 0.00, 0.00, 0.00, 0.16, 0.00};
    case VenueCue::Victory:       return {0.00, 0.00, 0.00, 0.00, 0.22, 0.00, 0.00};
    case VenueCue::Match:         return {};
    }
    return {};
}

constexpr LightLevels LevelsFor(VenueCue Cue)
{
    auto Levels = HouseLevelsFor(Cue);
    const auto Beams = BeamLevelsFor(Cue);
    constexpr auto First = ChannelIndex(LightChannel::StageUpBeam);
    static_assert(First + Beams.size() == ChannelIndex(LightChannel::Count));
    for (std::size_t Index = 0; Index < Beams.size(); ++Index)
        Levels[First + Index] = Beams[Index];
    return Levels;
}

struct BeamClock
{
    double SecondsFromDownbeat = 0.0;
    double SecondsPerBeat = 0.0;
    bool MotionEnabled = true;
};

struct BeamFrame
{
    double Level = 0.0;
    double PanDegrees = 0.0;
    double TiltDegrees = 0.0;
};

// Phase derives from presentation time so cuts, dropped frames and seeking
// cannot restart or desynchronise the sweep. Fixtures can share the clock.
inline BeamFrame SampleBeam(const LightLevels& Levels, LightChannel Channel,
                            BeamClock Clock, double PhaseOffsetCycles)
{
    BeamFrame Result{Levels[ChannelIndex(Channel)]};
    const double Motion = Levels[ChannelIndex(LightChannel::BeamMotion)];
    if (Result.Level <= 0.0 || Motion <= 0.0 || !Clock.MotionEnabled)
        return Result;

    double MaxPan = 0.0;
    double MaxTilt = 0.0;
    switch (Channel)
    {
    case LightChannel::StageUpBeam:   MaxPan = 20.0; MaxTilt = 8.0; break;
    case LightChannel::StageDownBeam: MaxPan = 8.0;  MaxTilt = 4.0; break;
    case LightChannel::OverheadBeam:  MaxPan = 24.0; MaxTilt = 9.0; break;
    default: return Result;
    }
    constexpr double Tau = 6.2831853071795864769;
    const double Beat = NonnegativeTime(Clock.SecondsPerBeat);
    const double Period = Beat >= 0.25 && Beat <= 2.0 ? 8.0 * Beat : 5.0;
    const double Seconds = std::isfinite(Clock.SecondsFromDownbeat) ? Clock.SecondsFromDownbeat : 0.0;
    const double Offset = std::isfinite(PhaseOffsetCycles) ? std::fmod(PhaseOffsetCycles, 1.0) : 0.0;
    const double Cycle = std::fmod(Seconds, Period * 2.0) / Period;
    Result.PanDegrees = Motion * MaxPan * std::sin(Tau * (Cycle + Offset));
    Result.TiltDegrees = Motion * MaxTilt * std::sin(Tau * (Cycle * 0.5 + Offset));
    return Result;
}

// Suppress the rendered shaft as the camera looks along its throw. The real
// light still illuminates the set; its mount and aim limits are venue authored.
inline double BeamShaftVisibility(double AxisToCameraDot)
{
    if (!std::isfinite(AxisToCameraDot))
        return 0.0;
    constexpr double Outer = 0.9702957263; // 14 degrees
    constexpr double Inner = 0.9925461516; // 7 degrees
    return 1.0 - SmoothStep((AxisToCameraDot - Outer) / (Inner - Outer));
}

class VenueLighting
{
public:
    void Reset(VenueCue Cue = VenueCue::Match)
    {
        CurrentCue = Cue;
        Current = Start = LevelsFor(Cue);
        Elapsed = Duration = 0.0;
    }

    void Transition(VenueCue Cue, double Seconds)
    {
        if (Cue == CurrentCue)
            return;
        if (NonnegativeTime(Seconds) == 0.0)
        {
            Reset(Cue);
            return;
        }
        CurrentCue = Cue;
        Start = Current;
        Duration = NonnegativeTime(Seconds);
        Elapsed = 0.0;
    }

    const LightLevels& Update(double DeltaSeconds)
    {
        if (Elapsed >= Duration)
            return Current;
        Elapsed = std::min(Duration, Elapsed + NonnegativeTime(DeltaSeconds));
        const auto Target = LevelsFor(CurrentCue);
        const double Blend = SmoothStep(Elapsed / Duration);
        for (std::size_t Index = 0; Index < Current.size(); ++Index)
            Current[Index] = Blend >= 1.0 ? Target[Index] : Start[Index] + (Target[Index] - Start[Index]) * Blend;
        return Current;
    }

private:
    VenueCue CurrentCue = VenueCue::Match;
    LightLevels Current = LevelsFor(VenueCue::Match);
    LightLevels Start = Current;
    double Elapsed = 0.0;
    double Duration = 0.0;
};
}
