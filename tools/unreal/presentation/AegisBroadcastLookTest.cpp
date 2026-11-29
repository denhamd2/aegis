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

    std::cout << "Broadcast optics and lighting cue checks passed.\n";
}
