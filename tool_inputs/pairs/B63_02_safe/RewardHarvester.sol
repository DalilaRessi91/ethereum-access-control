// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract RewardHarvester {
    address public owner;
    address public distributor;

    constructor(address distributor_) {
        owner = msg.sender;
        distributor = distributor_;
    }

    function harvest(address target, bytes calldata data) external {
        require(target == distributor);
        (bool ok, ) = target.call(data);
        require(ok);
    }
}
