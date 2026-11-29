#include "AegisHardCam.h"

#include <array>
#include <cassert>
#include <iostream>
#include <vector>

using namespace AegisHardCam;

namespace
{
using Points = std::vector<Point>;

void AddWrestler(Points& Scene, Point Feet, double Height = 190.0)
{
    for (double Width : {-35.0, 35.0})
        for (double Depth : {-24.0, 24.0})
            for (double Level : {0.0, Height})
                Scene.push_back({Feet.Lateral + Width, Feet.Depth + Depth, Feet.Height + Level});
}

View Solve(const Points& Scene, Coverage Mode, double Aspect = 16.0 / 9.0, const View* Prev = nullptr)
{
    const View Result = Frame(Scene.data(), Scene.size(), Aspect, Mode, Prev, 1.0 / 60.0);
    assert(Result.HasCoverage && Covers(Result, Scene.data(), Scene.size(), Aspect));
    return Result;
}
}

int main()
{
    assert(std::abs(HorizontalFov(17.0, 16.0 / 9.0) - 29.7563) < 0.02);

    Points Exchange;
    AddWrestler(Exchange, {-55, 0, 0});
    AddWrestler(Exchange, {55, 0, 0});
    const View Ring = Solve(Exchange, Coverage::Ring);
    assert(Ring.Distance >= NearDolly && Ring.Distance <= WideDolly &&
           Ring.PitchDown == BasePitch && Ring.Height == BaseHeight &&
           Ring.VerticalFov == BaseVerticalFov);

    Points Outside;
    AddWrestler(Outside, {-240, -490, -110});
    AddWrestler(Outside, {250, -440, -110});
    const View Floor = Solve(Outside, Coverage::ApronOrFloor, 16.0 / 9.0, &Ring);
    assert(Floor.Distance > Ring.Distance);
    Solve(Outside, Coverage::ApronOrFloor, 16.0 / 10.0, &Ring);
    Solve(Outside, Coverage::ApronOrFloor, 4.0 / 3.0, &Ring);

    Points Roof;
    AddWrestler(Roof, {-360, -465, 620});
    AddWrestler(Roof, {315, 80, 620});
    const View Elevated = Solve(Roof, Coverage::Elevated, 16.0 / 9.0, &Ring);
    assert(Elevated.Height > 620.0 && Elevated.PitchDown >= BasePitch);

    Points Fall;
    AddWrestler(Fall, {-360, -465, 620});
    AddWrestler(Fall, {260, 280, -110});
    Fall.push_back({-500, -525, -110}); // Required landing marker.
    const View HighAndLow = Solve(Fall, Coverage::Elevated, 16.0 / 9.0, &Elevated);
    assert(HighAndLow.Distance > Elevated.Distance);
    assert(HighAndLow.VerticalFov > BaseVerticalFov && HighAndLow.VerticalFov <= MaxVerticalFov);
    View Return = HighAndLow;
    for (int Tick = 0; Tick < 180; ++Tick)
        Return = Solve(Exchange, Coverage::Ring, 16.0 / 9.0, &Return);
    assert(std::abs(Return.Height - BaseHeight) < 0.01 &&
           std::abs(Return.PitchDown - BasePitch) < 0.01 &&
           std::abs(Return.VerticalFov - BaseVerticalFov) < 0.01);

    Points Motion = Exchange;
    for (Point& P : Motion)
        P.Lateral += 18.0;
    View Following = Solve(Motion, Coverage::Ring, 16.0 / 9.0, &Ring);
    assert(Following.Lateral > 0.0 && Following.Lateral < 18.0);
    for (int Tick = 0; Tick < 180; ++Tick)
        Following = Solve(Exchange, Coverage::Ring, 16.0 / 9.0, &Following);
    assert(std::abs(Following.Lateral) <= 12.0 && Following.Distance <= WideDolly);

    const std::array<Point, 2> Unframeable = {{{-10000, -7500, 0}, {10000, 7500, 2000}}};
    assert(!Frame(Unframeable.data(), Unframeable.size(), 16.0 / 9.0, Coverage::Elevated).HasCoverage);
    assert(!Frame(nullptr, 0, 16.0 / 9.0, Coverage::Ring, &Ring).HasCoverage);

    Visibility Route = RouteVisibility({}, false, true, 1.0 / 60.0);
    assert(Route.OnAlternate);
    for (int Tick = 0; Tick < 16; ++Tick)
        Route = RouteVisibility(Route, true, true, 1.0 / 60.0);
    assert(Route.OnAlternate);
    Route = RouteVisibility(Route, false, true, 1.0 / 60.0);
    assert(Route.OnAlternate && Route.ClearSeconds == 0.0);
    for (int Tick = 0; Tick < 24; ++Tick)
        Route = RouteVisibility(Route, true, true, 1.0 / 60.0);
    assert(!Route.OnAlternate);
    assert(!RouteVisibility({true}, true, false, 1.0 / 60.0).OnAlternate);

    InsertRequest Moment{Beat::Finisher, true, true, true, false, 1.3, 6.0};
    assert(MayInsert(Moment));
    Moment.Moment = Beat::Ordinary;
    assert(!MayInsert(Moment));
    Moment.Moment = Beat::LiveCount;
    Moment.InputWindowActive = true;
    assert(!MayInsert(Moment));
    Moment.InputWindowActive = false;
    Moment.CutsEnabled = false;
    assert(!MayInsert(Moment));
    Moment.CutsEnabled = true;
    Moment.CandidateReadable = false;
    assert(!MayInsert(Moment));
    Moment.CandidateReadable = true;
    Moment.CommittedOrVisibleCount = false;
    assert(!MayInsert(Moment));
    Moment.CommittedOrVisibleCount = true;
    Moment.RemainingSeconds = 0.5;
    assert(!MayInsert(Moment));
    Moment.RemainingSeconds = 1.3;
    Moment.AlreadyCovered = true;
    assert(!MayInsert(Moment));

    std::cout << "Hard camera framing and insert eligibility passed.\n";
}
