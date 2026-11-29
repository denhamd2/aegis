#include "AegisBroadcastLook.h"

#include <cassert>
#include <iostream>
#include <limits>

using namespace AegisBroadcast;

namespace
{
bool Close(double First, double Second)
{
    return std::abs(First - Second) < 1e-8;
}

double Level(const LightLevels& Values, LightChannel Channel)
{
    return Values[ChannelIndex(Channel)];
}
}

int main()
{
    ShotOptics Camera;
    ShotInput Input;
    Input.NearSubject = 280.0;
    Input.FarSubject = 400.0;
    Input.Foreground = 80.0;
    Optics View = Camera.Update(Input);
    assert(View.ResetCameraHistory && View.FocusDistance == 0.0 && View.MotionBlur == 0.0);
    Input.DeltaSeconds = 1.0 / 60.0;
    assert(!Camera.Update(Input).ResetCameraHistory);
    Input.Kind = Shot::Traversal;
    View = Camera.Update(Input);
    assert(View.FocusDistance == 0.0 && View.YawOffset == 0.0);

    Input.Kind = Shot::ActionInsert;
    View = Camera.Update(Input);
    assert(View.ResetCameraHistory && Close(View.FocusDistance, 112000.0 / 340.0));
    assert(View.FStop == 8.0 && View.MotionBlur == 0.0);
    Input.Kind = Shot::RefereeCount;
    assert(Camera.Update(Input).FStop == 9.0);

    Input.Kind = Shot::EntranceReveal;
    ++Input.Id;
    View = Camera.Update(Input);
    assert(View.ResetCameraHistory && View.FocusDistance == 80.0);
    Input.DeltaSeconds = ShotOptics::FocusPullSeconds * 0.5;
    View = Camera.Update(Input);
    assert(!View.ResetCameraHistory && Close(View.FocusDistance, (80.0 + 112000.0 / 340.0) * 0.5));
    View = Camera.Update(Input);
    assert(Close(View.FocusDistance, 112000.0 / 340.0));
    Input.DeltaSeconds = 1.0 / 60.0;
    Input.NearSubject = 490.0;
    Input.FarSubject = 490.0;
    assert(Camera.Update(Input).FocusDistance == 490.0);
    Input.CameraCut = true;
    View = Camera.Update(Input);
    assert(View.ResetCameraHistory && View.FocusDistance == 80.0);
    Input.CameraCut = false;
    Input.Kind = Shot::EntrancePose;
    Input.NearSubject = std::numeric_limits<double>::quiet_NaN();
    assert(Camera.Update(Input).FocusDistance == 0.0);

    Input.NearSubject = Input.FarSubject = 250.0;
    Input.Kind = Shot::RingsideHandheld;
    ++Input.Id;
    assert(Camera.Update(Input).RightOffset == 0.0);
    Input.DeltaSeconds = 0.5;
    View = Camera.Update(Input);
    assert(std::abs(View.RightOffset) > 0.01 && std::abs(View.RightOffset) <= 0.85);
    assert(std::abs(View.PitchOffset) <= 0.15);
    Input.HandheldEnabled = Input.DepthOfFieldEnabled = Input.MotionBlurEnabled = false;
    View = Camera.Update(Input);
    assert(View.RightOffset == 0.0 && View.HeightOffset == 0.0 && View.PitchOffset == 0.0 &&
           View.YawOffset == 0.0 && View.FocusDistance == 0.0 && View.MotionBlur == 0.0);
    Input.Kind = Shot::PyroWide;
    Input.HandheldEnabled = Input.DepthOfFieldEnabled = Input.MotionBlurEnabled = true;
    assert(Camera.Update(Input).FocusDistance == 0.0);
    Input.Kind = Shot::VictoryPose;
    assert(Camera.Update(Input).FStop == 4.5);
    Input.Kind = Shot::ArenaWide;
    assert(Camera.Update(Input).FStop == 0.0);

    VenueLighting Venue;
    const LightLevels Match = Venue.Update(0.0);
    assert(Level(Match, LightChannel::RingKey) > Level(Match, LightChannel::CrowdFront));
    assert(Level(Match, LightChannel::CrowdFront) > Level(Match, LightChannel::CrowdMiddle));
    assert(Level(Match, LightChannel::CrowdMiddle) > Level(Match, LightChannel::CrowdUpper));
    Venue.Transition(VenueCue::Entrance, 0.5);
    assert(Venue.Update(0.0) == Match);
    const LightLevels Half = Venue.Update(0.25);
    assert(Close(Level(Half, LightChannel::RingKey), 0.69));
    Venue.Transition(VenueCue::Entrance, 0.5);
    assert(Venue.Update(0.25) == LevelsFor(VenueCue::Entrance));
    Venue.Transition(VenueCue::CodyReveal, 0.2);
    assert(Level(Venue.Update(0.2), LightChannel::PortalFog) == 1.0);
    Venue.Transition(VenueCue::StagePyro, 0.2);
    const LightLevels FadingFog = Venue.Update(0.1);
    assert(Close(Level(FadingFog, LightChannel::PortalFog), 0.5));
    Venue.Transition(VenueCue::Victory, 0.2);
    assert(Venue.Update(0.0) == FadingFog);
    assert(Venue.Update(0.2) == LevelsFor(VenueCue::Victory));
    Venue.Transition(VenueCue::CellRoof, 0.0);
    assert(Level(Venue.Update(0.0), LightChannel::Cell) > Level(Match, LightChannel::Cell));
    Venue.Reset();
    assert(Venue.Update(0.0) == Match);

    const auto Stage = LightChannel::StageUpBeam;
    const auto Truss = LightChannel::OverheadBeam;
    const auto Follow = LightChannel::RampFollow;
    const auto Pose = LightChannel::PoseKey;
    const auto Cell = LightChannel::CellShaft;
    const BeamClock Downbeat{0.0, 0.5};
    const BeamClock OneBeatLater{0.5, 0.5};
    const auto Open = LevelsFor(VenueCue::ShowOpen);
    assert(Level(Open, Stage) > Level(Open, Truss));
    assert(SampleBeam(Open, Stage, Downbeat, 0.0).PanDegrees == 0.0);
    const auto Sweeping = SampleBeam(Open, Stage, OneBeatLater, 0.0);
    assert(Sweeping.Level > 0.0 && Sweeping.PanDegrees > 10.0 && Sweeping.PanDegrees < 20.0);
    assert(Sweeping.TiltDegrees > 0.0 && Sweeping.TiltDegrees < 8.0);
    assert(Close(SampleBeam(Open, Stage, OneBeatLater, 0.5).PanDegrees,
                 -Sweeping.PanDegrees));
    assert(Close(SampleBeam(Open, Stage, BeamClock{8.5, 0.5}, 0.0).TiltDegrees,
                 Sweeping.TiltDegrees));
    assert(SampleBeam(Open, Stage, BeamClock{0.5, 0.5, false}, 0.25).PanDegrees == 0.0);
    const auto Nan = std::numeric_limits<double>::quiet_NaN();
    assert(std::isfinite(SampleBeam(Open, Stage, BeamClock{Nan, Nan}, Nan).TiltDegrees));

    Venue.Reset(VenueCue::ShowOpen);
    Venue.Transition(VenueCue::StagePyro, 0.20);
    const auto BeforePyro = Venue.Update(0.10);
    assert(Close(SampleBeam(BeforePyro, Stage, OneBeatLater, 0.0).PanDegrees,
                 Sweeping.PanDegrees * 0.5));
    const auto Pyro = Venue.Update(0.10);
    assert(SampleBeam(Pyro, Stage, OneBeatLater, 0.25).PanDegrees == 0.0);
    assert(Level(Pyro, Stage) < Level(Open, Stage));
    const auto Ramp = LevelsFor(VenueCue::RampWalk);
    assert(Level(Ramp, Follow) > Level(Ramp, Stage));
    assert(SampleBeam(Ramp, Follow, OneBeatLater, 0.25).TiltDegrees == 0.0);
    assert(Level(LevelsFor(VenueCue::EntrancePose), Pose) > Level(Ramp, Pose));

    const auto Lowering = LevelsFor(VenueCue::CellLower);
    const auto Roof = LevelsFor(VenueCue::CellRoof);
    assert(Level(Lowering, Cell) > Level(Roof, Cell) && Level(Roof, Cell) > 0.0);
    assert(SampleBeam(Roof, Cell, OneBeatLater, 0.25).PanDegrees == 0.0);
    assert(Level(Roof, Stage) == 0.0 && Level(Roof, Truss) == 0.0);
    Venue.Transition(VenueCue::RampWalk, 2.0);
    Venue.Update(0.4);
    Venue.Reset(); // Entrance skip or the bell must clear in-flight fades.
    assert(Venue.Update(1.0) == Match);
    for (auto Channel : {Stage, Truss, Follow, Pose, Cell, LightChannel::StageDownBeam})
        assert(SampleBeam(Match, Channel, OneBeatLater, 0.25).Level == 0.0);

    assert(BeamShaftVisibility(0.0) == 1.0 && BeamShaftVisibility(-1.0) == 1.0);
    assert(BeamShaftVisibility(1.0) == 0.0 && BeamShaftVisibility(Nan) == 0.0);
    assert(BeamShaftVisibility(0.98) > 0.0 && BeamShaftVisibility(0.98) < 1.0);
    assert(BeamShaftVisibility(0.98) > BeamShaftVisibility(0.99));

    std::cout << "Broadcast optics and lighting cue checks passed.\n";
}
