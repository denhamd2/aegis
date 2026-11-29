#include "AegisSetPieceCoverage.h"

#include <cassert>
#include <iostream>
#include <limits>

using namespace AegisSetPieces;

int main()
{
    std::array<LadderRoute, 2> Routes{};
    for (std::size_t Side = 0; Side < Routes.size(); ++Side)
    {
        const double Sign = Side == 0 ? -1.0 : 1.0;
        auto& Route = Routes[Side];
        Route.Mount = {0.0, Sign * 96.6, 0.0};
        for (std::size_t Rung = 0; Rung < Route.Treads.size(); ++Rung)
            Route.Treads[Rung] = {0.0, Sign * (61.86 - 6.75 * static_cast<double>(Rung)),
                30.33 + 29.23 * static_cast<double>(Rung)};
    }
    assert(RoutesValid(Routes));
    const double NaN = std::numeric_limits<double>::quiet_NaN();
    assert(ApproachSide({0.0, -87.0, 0.0}) == LadderSide::Front);
    assert(ApproachSide({0.0, 87.0, 0.0}) == LadderSide::Back);
    assert(!ApproachSide({1.0, 0.0, 0.0}) && !ApproachSide({0.0, NaN, 0.0}));
    assert(FootTarget(Routes[0], -1.0).Depth == Routes[0].Mount.Depth);
    assert(FootTarget(Routes[0], NaN).Depth == Routes[0].Mount.Depth);
    assert(FootTarget(Routes[0], 15.0).Depth == Routes[0].Treads.back().Depth);
    const auto Near = FootTarget(Routes[0], 4.5);
    const auto Far = FootTarget(Routes[1], 4.5);
    assert(Near.Height == Far.Height && Near.Depth == -Far.Depth);
    Routes[1].Treads[3] = Routes[1].Treads[2];
    assert(!RoutesValid(Routes));

    for (auto LeadingSide : {LadderSide::Front, LadderSide::Back})
    {
        const auto OtherSide = LeadingSide == LadderSide::Front ? LadderSide::Back : LadderSide::Front;
        LadderOccupancy Ladder;
        const Lease First = Ladder.Reserve(LeadingSide, 7);
        assert(First && Ladder.Reserve(LeadingSide, 7).Serial == First.Serial);
        assert(!Ladder.Reserve(OtherSide, 7));
        assert(!Ladder.Reserve(LeadingSide, 9));
        const Lease Second = Ladder.Reserve(OtherSide, 9);
        assert(Second && First.Serial != Second.Serial);
        assert(Ladder.CommitRung(First, LastSharedRung) == LastSharedRung);
        assert(Ladder.CommitRung(Second, LastSharedRung) == LastSharedRung);
        assert(!Ladder.StartPose(First, 400));
        assert(Ladder.CommitRung(First, RungCount) == RungCount);
        assert(Ladder.CommitRung(Second, RungCount) == LastSharedRung);
        assert(Ladder.StartPose(First, 400));
        assert(Ladder.PoseActive(First, 400) && Ladder.PoseActive(First, 400 + PoseTicks - 1));
        assert(!Ladder.PoseActive(First, 399) && !Ladder.PoseActive(First, 400 + PoseTicks));
        assert(!Ladder.StartPose(First, 400 + PoseTicks));
        Ladder.StopPose(First);
        assert(!Ladder.PoseActive(First, 400));
        assert(Ladder.CommitRung(First, LastSharedRung) == LastSharedRung);
        assert(Ladder.CommitRung(Second, RungCount) == RungCount);
        assert(Ladder.StartPose(Second, 500));
        assert(Ladder.CommitRung(Second, 8) == 8);
        assert(!Ladder.PoseActive(Second, 501));
        Ladder.Release(Second);
        assert(!Ladder.CommitRung(Second, 4));
        const Lease Reused = Ladder.Reserve(OtherSide, 9);
        Ladder.Release(Second);
        assert(Reused.Serial != Second.Serial && Ladder.CommitRung(Reused, 3) == 3);
        Ladder.Reset();
        assert(!Ladder.PoseActive(First, 460) && !Ladder.CommitRung(Reused, 2));
        const auto AfterReset = Ladder.Reserve(OtherSide, 9);
        assert(AfterReset.Serial != Reused.Serial);
    }

    const auto DiveMoves = std::array<AerialMove, 4>{{
        {1, 12, 50, 80, 40.0, 280.0, true, false}, // Generic leap has no defender role.
        {2, 22, 72, 116, 160.0, 280.0, true, true},
        {3, 0, 0, 60, 70.0, 280.0, true, true}, // Invalid contact clock.
        {4, 18, 55, 80, 70.0, 155.0, true, true},
    }};
    const Footprint Torso{67.0, 29.0};
    const Footprint FrameBase{34.0, 72.0};
    const std::array<LandingLane, 4> Lanes{{
        {{120.0, 0.0, 1.0}, 118.0, true, false}, // Apron or rail blocks the drag.
        {{140.0, 0.0, 45.0}, 140.0, true, true}, // Different supporting surface.
        {{0.0, 160.0, 0.0}, 160.0, true, true},
        {{-136.0, 0.0, 0.0}, 136.0, true, true},
    }};
    const LandingLane Under{{0.0, 0.0, 0.0}, 50.0, false, false};
    const auto Dive = [&](bool Down, bool CanDrag, LandingLane Current)
    {
        return PlanDive(Down, CanDrag, Torso, FrameBase, Current, Lanes.data(), Lanes.size(),
                        DiveMoves.data(), DiveMoves.size());
    };
    assert(Dive(true, true, Under).Action == DiveSetup::DragBeforeClimb);
    assert(Dive(true, true, Under).Move == 4 && Dive(true, true, Under).Landing.Lateral == -136.0);
    assert(Dive(true, false, Under).Action == DiveSetup::Blocked);
    assert(Dive(false, true, Under).Action == DiveSetup::Blocked);
    assert(Dive(true, true, Lanes[2]).Action == DiveSetup::ClimbOrLaunch);
    assert(Dive(true, false, Lanes[2]).Move == 2);
    assert(Dive(true, false, LandingLane{Lanes[2].Target, 350.0, true, true}).Move == 0);
    assert(Dive(true, false, LandingLane{Lanes[2].Target, 200.0, false, true}).Move == 0);
    assert(ExtraFlightHeight(264.0, 137.5, 0.0) == 126.5);
    assert(ExtraFlightHeight(264.0, 137.5, 0.5) == 63.25);
    assert(ExtraFlightHeight(264.0, 137.5, 1.0) == 0.0);

    const std::array<Point, 5> Table{{{-92.0, -45.0, 0.0}, {92.0, 40.0, 75.0},
        {-87.0, 30.0, 157.0}, {87.0, 45.0, 125.0}, {0.0, -25.0, 90.0}}};
    auto Frame = FrameInsert(PropBeat::TableBreak, View{}, Table.data(), Table.size(), 16.0 / 9.0);
    assert(Frame.HasCoverage && Frame.Distance < View{}.Distance && Frame.PitchDown == 16.0);
    assert(AegisHardCam::Covers(Frame, Table.data(), Table.size(), 16.0 / 9.0));
    AegisHardCam::InsertRequest Policy{};
    Policy.CutsEnabled = true;
    Policy.SecondsSinceLastInsert = 6.0;
    Policy.RemainingSeconds = 0.95;
    assert(CanStartInsert(PropBeat::TableBreak, true, true, Frame, Policy));
    assert(!CanStartInsert(PropBeat::TableBreak, false, true, Frame, Policy));
    assert(!CanStartInsert(PropBeat::TableBreak, true, false, Frame, Policy));
    Policy.AlreadyCovered = true;
    assert(!CanStartInsert(PropBeat::TableBreak, true, true, Frame, Policy));
    Policy.AlreadyCovered = false;
    Policy.InputWindowActive = true;
    assert(!CanStartInsert(PropBeat::TableBreak, true, true, Frame, Policy));
    Policy.InputWindowActive = false;
    Policy.CutsEnabled = false;
    assert(!CanStartInsert(PropBeat::TableBreak, true, true, Frame, Policy));

    const std::array<Point, 3> Ladder{{{-42.0, -20.0, 235.0}, {30.0, 8.0, 427.0},
        {28.0, 14.0, 304.0}}};
    Frame = FrameInsert(PropBeat::LadderTopPose, View{}, Ladder.data(), Ladder.size(), 16.0 / 9.0);
    assert(Frame.HasCoverage && Frame.Height > 400.0 && Frame.PitchDown == 9.0);
    const std::array<Point, 2> Split{{{30.0, 0.0, 427.0}, {0.0, -20.0, -100.0}}};
    assert(!FrameInsert(PropBeat::LadderTopPose, View{}, Split.data(), Split.size(), 16.0 / 9.0).HasCoverage);
    std::cout << "Set-piece routes, occupancy, pose lifetime and insert checks passed.\n";
}
